"""
Table extraction service using Tabula (Java-based) and Camelot (PDF-only).

Extracts structured data from tables in PDF documents.
"""

import os
import tempfile
from typing import List, Dict, Any, Optional
import logging
from pathlib import Path

import pandas as pd
try:
    import camelot
except ImportError:
    camelot = None

try:
    import tabula
except ImportError:
    tabula = None

import pdfplumber

logger = logging.getLogger(__name__)


class TableExtractionService:
    """
    Multi-engine table extraction with fallback strategies.
    
    Engines (in order of preference):
    1. Camelot (best for complex PDF tables)
    2. pdfplumber (good for simple tables)
    3. Tabula (Java-based, requires Java installation)
    
    Features:
    - Auto-detection of table presence
    - Multiple extraction strategies
    - Quality scoring per table
    - CSV/JSON export
    """
    
    def __init__(self):
        self.engines = {
            "camelot": camelot is not None,
            "pdfplumber": True,  # Always available
            "tabula": tabula is not None
        }
        
        logger.info(f"Table extraction engines available: {[k for k, v in self.engines.items() if v]}")
    
    def extract_tables_from_pdf(
        self,
        pdf_path: str,
        strategy: str = "auto"
    ) -> Dict[str, Any]:
        """
        Extract all tables from a PDF document.
        
        Args:
            pdf_path: Path to PDF file
            strategy: Extraction strategy ('auto', 'camelot', 'pdfplumber', 'tabula')
        
        Returns:
            {
                "has_tables": bool,
                "table_count": int,
                "tables": List[Dict],
                "extraction_method": str,
                "quality_score": float
            }
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        # Auto-detect best engine
        if strategy == "auto":
            if self.engines["camelot"]:
                strategy = "camelot"
            elif self.engines["pdfplumber"]:
                strategy = "pdfplumber"
            elif self.engines["tabula"]:
                strategy = "tabula"
            else:
                raise RuntimeError("No table extraction engine available")
        
        # Extract with chosen strategy
        if strategy == "camelot" and self.engines["camelot"]:
            result = self._extract_with_camelot(pdf_path)
        elif strategy == "pdfplumber":
            result = self._extract_with_pdfplumber(pdf_path)
        elif strategy == "tabula" and self.engines["tabula"]:
            result = self._extract_with_tabula(pdf_path)
        else:
            raise ValueError(f"Extraction strategy '{strategy}' not available")
        
        return result
    
    def _extract_with_camelot(self, pdf_path: str) -> Dict[str, Any]:
        """Extract tables using Camelot (best quality, PDF-only)."""
        try:
            # Try lattice method first (for bordered tables)
            tables_lattice = camelot.read_pdf(
                pdf_path,
                flavor='lattice',
                pages='all'
            )
            
            # Try stream method (for borderless tables)
            tables_stream = camelot.read_pdf(
                pdf_path,
                flavor='stream',
                pages='all'
            )
            
            # Combine and deduplicate
            all_tables = tables_lattice
            for table in tables_stream:
                # Check if not already extracted
                is_duplicate = False
                for existing in tables_lattice:
                    if table.page == existing.page and table.parsing_report['accuracy'] < existing.parsing_report['accuracy']:
                        is_duplicate = True
                        break
                
                if not is_duplicate:
                    all_tables.append(table)
            
            # Convert to structured format
            extracted_tables = []
            total_accuracy = 0
            
            for i, table in enumerate(all_tables):
                df = table.df
                
                # Get table metadata
                accuracy = table.parsing_report['accuracy']
                total_accuracy += accuracy
                
                # Convert to records
                data = df.to_dict(orient='records')
                
                extracted_tables.append({
                    "table_id": i + 1,
                    "page": table.page,
                    "rows": len(df),
                    "columns": len(df.columns),
                    "accuracy": round(accuracy, 3),
                    "data": data,
                    "headers": df.columns.tolist() if not df.columns.empty else [],
                    "extraction_method": "camelot"
                })
            
            avg_quality = total_accuracy / len(all_tables) if all_tables else 0
            
            return {
                "has_tables": len(extracted_tables) > 0,
                "table_count": len(extracted_tables),
                "tables": extracted_tables,
                "extraction_method": "camelot",
                "quality_score": round(avg_quality, 3)
            }
        
        except Exception as e:
            logger.error(f"Camelot extraction failed: {e}")
            # Fallback to pdfplumber
            return self._extract_with_pdfplumber(pdf_path)
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> Dict[str, Any]:
        """Extract tables using pdfplumber (good for simple tables)."""
        try:
            extracted_tables = []
            
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    tables = page.extract_tables()
                    
                    for table_idx, table in enumerate(tables):
                        if not table or len(table) == 0:
                            continue
                        
                        # Convert to DataFrame for easier handling
                        df = pd.DataFrame(table[1:], columns=table[0] if table[0] else None)
                        
                        # Clean empty rows/columns
                        df = df.dropna(how='all').dropna(axis=1, how='all')
                        
                        if df.empty:
                            continue
                        
                        # Calculate quality score (simple heuristic)
                        non_null_cells = df.count().sum()
                        total_cells = df.size
                        quality = non_null_cells / total_cells if total_cells > 0 else 0
                        
                        extracted_tables.append({
                            "table_id": len(extracted_tables) + 1,
                            "page": page_num,
                            "rows": len(df),
                            "columns": len(df.columns),
                            "accuracy": round(quality, 3),
                            "data": df.to_dict(orient='records'),
                            "headers": df.columns.tolist(),
                            "extraction_method": "pdfplumber"
                        })
            
            avg_quality = sum(t["accuracy"] for t in extracted_tables) / len(extracted_tables) if extracted_tables else 0
            
            return {
                "has_tables": len(extracted_tables) > 0,
                "table_count": len(extracted_tables),
                "tables": extracted_tables,
                "extraction_method": "pdfplumber",
                "quality_score": round(avg_quality, 3)
            }
        
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
            return {
                "has_tables": False,
                "table_count": 0,
                "tables": [],
                "extraction_method": "pdfplumber",
                "quality_score": 0.0,
                "error": str(e)
            }
    
    def _extract_with_tabula(self, pdf_path: str) -> Dict[str, Any]:
        """Extract tables using Tabula (requires Java)."""
        try:
            # Extract all tables from all pages
            dfs = tabula.read_pdf(
                pdf_path,
                pages='all',
                multiple_tables=True,
                lattice=True  # Try lattice first
            )
            
            # If lattice didn't work, try stream
            if not dfs:
                dfs = tabula.read_pdf(
                    pdf_path,
                    pages='all',
                    multiple_tables=True,
                    stream=True
                )
            
            extracted_tables = []
            
            for i, df in enumerate(dfs):
                if df.empty:
                    continue
                
                # Calculate quality
                non_null_cells = df.count().sum()
                total_cells = df.size
                quality = non_null_cells / total_cells if total_cells > 0 else 0
                
                extracted_tables.append({
                    "table_id": i + 1,
                    "page": None,  # Tabula doesn't provide page info easily
                    "rows": len(df),
                    "columns": len(df.columns),
                    "accuracy": round(quality, 3),
                    "data": df.to_dict(orient='records'),
                    "headers": df.columns.tolist(),
                    "extraction_method": "tabula"
                })
            
            avg_quality = sum(t["accuracy"] for t in extracted_tables) / len(extracted_tables) if extracted_tables else 0
            
            return {
                "has_tables": len(extracted_tables) > 0,
                "table_count": len(extracted_tables),
                "tables": extracted_tables,
                "extraction_method": "tabula",
                "quality_score": round(avg_quality, 3)
            }
        
        except Exception as e:
            logger.error(f"Tabula extraction failed: {e}")
            return {
                "has_tables": False,
                "table_count": 0,
                "tables": [],
                "extraction_method": "tabula",
                "quality_score": 0.0,
                "error": str(e)
            }
    
    def save_tables_to_csv(
        self,
        tables: List[Dict[str, Any]],
        output_dir: str
    ) -> List[str]:
        """
        Save extracted tables to CSV files.
        
        Args:
            tables: List of table dictionaries
            output_dir: Directory to save CSV files
        
        Returns:
            List of saved file paths
        """
        os.makedirs(output_dir, exist_ok=True)
        saved_files = []
        
        for table in tables:
            table_id = table["table_id"]
            page = table.get("page", "unknown")
            
            # Create DataFrame
            df = pd.DataFrame(table["data"])
            
            # Save to CSV
            filename = f"table_{table_id}_page_{page}.csv"
            filepath = os.path.join(output_dir, filename)
            
            df.to_csv(filepath, index=False)
            saved_files.append(filepath)
            
            logger.info(f"Saved table {table_id} to {filepath}")
        
        return saved_files
    
    def detect_table_presence(self, pdf_path: str) -> bool:
        """
        Quick check if PDF contains tables (doesn't extract them).
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            True if tables detected, False otherwise
        """
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages[:5]:  # Check first 5 pages
                    tables = page.extract_tables()
                    if tables:
                        return True
            return False
        except Exception as e:
            logger.error(f"Table detection failed: {e}")
            return False
    
    def get_table_summary(self, tables: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get summary statistics for extracted tables.
        
        Args:
            tables: List of extracted tables
        
        Returns:
            Summary statistics
        """
        if not tables:
            return {
                "total_tables": 0,
                "total_rows": 0,
                "total_cells": 0,
                "avg_quality": 0.0
            }
        
        total_rows = sum(t["rows"] for t in tables)
        total_cells = sum(t["rows"] * t["columns"] for t in tables)
        avg_quality = sum(t["accuracy"] for t in tables) / len(tables)
        
        return {
            "total_tables": len(tables),
            "total_rows": total_rows,
            "total_cells": total_cells,
            "avg_quality": round(avg_quality, 3),
            "tables_by_page": self._group_by_page(tables)
        }
    
    def _group_by_page(self, tables: List[Dict[str, Any]]) -> Dict[int, int]:
        """Group tables by page number."""
        by_page = {}
        for table in tables:
            page = table.get("page")
            if page:
                by_page[page] = by_page.get(page, 0) + 1
        return by_page
