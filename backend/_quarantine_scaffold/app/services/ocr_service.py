"""
OCR Service for Phase 1B
Handles text extraction from scanned PDFs using Tesseract
Supports Arabic and French with preprocessing
"""
import os
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import tempfile
from dataclasses import dataclass

try:
    import pytesseract
    from pdf2image import convert_from_path
    from PIL import Image, ImageEnhance, ImageFilter
    import cv2
    import numpy as np
    DEPS_AVAILABLE = True
except ImportError:
    DEPS_AVAILABLE = False
    logging.warning("OCR dependencies not installed. Run: pip install pytesseract pdf2image opencv-python Pillow")

logger = logging.getLogger(__name__)


@dataclass
class OCRResult:
    """OCR processing result"""
    text: str
    confidence: float
    language: str
    page_count: int
    processing_time: float
    preprocessing_applied: bool
    method: str = "tesseract"
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class OCRService:
    """
    Optical Character Recognition service
    Extracts text from scanned PDFs with quality enhancement
    """
    
    # Tesseract language codes
    LANGUAGE_MAP = {
        "fr": "fra",  # French
        "ar": "ara",  # Arabic
        "en": "eng",  # English
        "es": "spa",  # Spanish
    }
    
    # Confidence thresholds
    MIN_CONFIDENCE = 60  # Below this, flag as low quality
    GOOD_CONFIDENCE = 80  # Above this, considered good
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """
        Initialize OCR service
        
        Args:
            tesseract_path: Path to Tesseract executable (Windows: C:/Program Files/Tesseract-OCR/tesseract.exe)
        """
        if not DEPS_AVAILABLE:
            raise ImportError("OCR dependencies not installed")
        
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        # Verify Tesseract is available
        try:
            version = pytesseract.get_tesseract_version()
            logger.info(f"Tesseract version: {version}")
        except Exception as e:
            logger.error(f"Tesseract not found: {e}")
            raise RuntimeError("Tesseract not installed or not in PATH")
    
    def is_scanned_pdf(self, pdf_path: str) -> bool:
        """
        Detect if PDF is scanned (image-based) vs native text
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            True if scanned, False if native text
        """
        try:
            from PyPDF2 import PdfReader
            
            reader = PdfReader(pdf_path)
            
            # Check first 3 pages
            pages_to_check = min(3, len(reader.pages))
            text_chars_total = 0
            
            for i in range(pages_to_check):
                page = reader.pages[i]
                text = page.extract_text()
                text_chars_total += len(text.strip())
            
            # If very little text extracted, likely scanned
            avg_chars_per_page = text_chars_total / pages_to_check
            
            # Threshold: < 50 chars per page → scanned
            is_scanned = avg_chars_per_page < 50
            
            logger.info(f"PDF analysis: avg {avg_chars_per_page:.0f} chars/page → {'scanned' if is_scanned else 'native'}")
            return is_scanned
            
        except Exception as e:
            logger.warning(f"Could not analyze PDF: {e}. Assuming scanned.")
            return True
    
    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Enhance image quality for better OCR
        
        Preprocessing steps:
        1. Convert to grayscale
        2. Increase contrast
        3. Denoise
        4. Sharpen
        5. Binarize (threshold)
        
        Args:
            image: PIL Image
            
        Returns:
            Preprocessed PIL Image
        """
        # Convert to numpy array
        img_array = np.array(image)
        
        # Convert to grayscale
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        
        # Increase contrast with CLAHE
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        contrasted = clahe.apply(denoised)
        
        # Binarization (Otsu's method)
        _, binary = cv2.threshold(contrasted, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Convert back to PIL Image
        processed = Image.fromarray(binary)
        
        # Additional PIL enhancements
        processed = processed.filter(ImageFilter.SHARPEN)
        
        return processed
    
    def detect_language(self, image: Image.Image) -> str:
        """
        Auto-detect document language using Tesseract OSD
        
        Args:
            image: PIL Image
            
        Returns:
            Language code (fra, ara, eng, spa)
        """
        try:
            # Tesseract OSD (Orientation and Script Detection)
            osd = pytesseract.image_to_osd(image)
            
            # Parse script info
            if "Arabic" in osd:
                return "ara"
            elif "Latin" in osd:
                # Default to French for Latin script
                return "fra"
            else:
                return "eng"
                
        except Exception as e:
            logger.warning(f"Language detection failed: {e}. Defaulting to French.")
            return "fra"
    
    def extract_text_from_image(
        self,
        image: Image.Image,
        language: str = "fra",
        preprocess: bool = True
    ) -> Tuple[str, float]:
        """
        Extract text from a single image
        
        Args:
            image: PIL Image
            language: Tesseract language code (fra, ara, eng, spa)
            preprocess: Apply preprocessing
            
        Returns:
            Tuple of (text, confidence)
        """
        # Preprocess if enabled
        if preprocess:
            image = self.preprocess_image(image)
        
        # OCR with detailed data
        data = pytesseract.image_to_data(
            image,
            lang=language,
            output_type=pytesseract.Output.DICT
        )
        
        # Extract text
        text = pytesseract.image_to_string(image, lang=language)
        
        # Calculate average confidence
        confidences = [int(conf) for conf in data['conf'] if conf != '-1']
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        return text, avg_confidence
    
    def process_pdf(
        self,
        pdf_path: str,
        language: Optional[str] = None,
        preprocess: bool = True,
        max_pages: Optional[int] = None
    ) -> OCRResult:
        """
        Process entire PDF with OCR
        
        Args:
            pdf_path: Path to PDF file
            language: Language code (fr, ar, en, es). Auto-detect if None.
            preprocess: Apply image preprocessing
            max_pages: Limit pages to process (for testing)
            
        Returns:
            OCRResult with extracted text and metadata
        """
        import time
        start_time = time.time()
        
        warnings = []
        
        # Check if file exists
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        logger.info(f"Starting OCR: {pdf_path}")
        
        # Convert PDF to images
        try:
            images = convert_from_path(
                pdf_path,
                dpi=300,  # High DPI for quality
                fmt='png'
            )
        except Exception as e:
            logger.error(f"Failed to convert PDF to images: {e}")
            raise RuntimeError(f"PDF conversion failed: {e}")
        
        total_pages = len(images)
        if max_pages:
            images = images[:max_pages]
            warnings.append(f"Limited to {max_pages} pages (total: {total_pages})")
        
        logger.info(f"Processing {len(images)} pages")
        
        # Auto-detect language from first page if not specified
        if language is None:
            detected_lang = self.detect_language(images[0])
            language = detected_lang
            logger.info(f"Auto-detected language: {language}")
        else:
            # Convert to Tesseract code
            language = self.LANGUAGE_MAP.get(language, language)
        
        # Process each page
        all_text = []
        all_confidences = []
        
        for i, image in enumerate(images):
            logger.info(f"Processing page {i + 1}/{len(images)}")
            
            try:
                text, confidence = self.extract_text_from_image(
                    image,
                    language=language,
                    preprocess=preprocess
                )
                
                all_text.append(text)
                all_confidences.append(confidence)
                
                logger.info(f"Page {i + 1}: {len(text)} chars, {confidence:.1f}% confidence")
                
            except Exception as e:
                logger.error(f"Failed to process page {i + 1}: {e}")
                warnings.append(f"Page {i + 1} failed: {str(e)}")
                all_text.append("")
                all_confidences.append(0)
        
        # Combine results
        full_text = "\n\n--- Page Break ---\n\n".join(all_text)
        avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0
        
        processing_time = time.time() - start_time
        
        # Quality warnings
        if avg_confidence < self.MIN_CONFIDENCE:
            warnings.append(f"Low OCR confidence: {avg_confidence:.1f}%")
        
        result = OCRResult(
            text=full_text,
            confidence=avg_confidence,
            language=language,
            page_count=len(images),
            processing_time=processing_time,
            preprocessing_applied=preprocess,
            warnings=warnings
        )
        
        logger.info(f"OCR complete: {len(full_text)} chars, {avg_confidence:.1f}% confidence, {processing_time:.1f}s")
        
        return result
    
    def save_result(self, result: OCRResult, output_path: str):
        """
        Save OCR result to text file
        
        Args:
            result: OCRResult object
            output_path: Path to save text file
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(result.text)
        
        # Also save metadata
        metadata_path = output_path + ".meta.txt"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            f.write(f"OCR Metadata\n")
            f.write(f"============\n\n")
            f.write(f"Confidence: {result.confidence:.2f}%\n")
            f.write(f"Language: {result.language}\n")
            f.write(f"Pages: {result.page_count}\n")
            f.write(f"Processing Time: {result.processing_time:.2f}s\n")
            f.write(f"Preprocessing: {result.preprocessing_applied}\n")
            f.write(f"Method: {result.method}\n")
            
            if result.warnings:
                f.write(f"\nWarnings:\n")
                for warning in result.warnings:
                    f.write(f"  - {warning}\n")
        
        logger.info(f"OCR result saved: {output_path}")


# Convenience functions

def quick_ocr(pdf_path: str, language: str = "fr") -> str:
    """
    Quick OCR extraction (simple interface)
    
    Args:
        pdf_path: Path to PDF
        language: Language code (fr, ar, en, es)
        
    Returns:
        Extracted text
    """
    service = OCRService()
    result = service.process_pdf(pdf_path, language=language)
    return result.text


def ocr_with_quality_check(pdf_path: str, language: str = "fr", min_confidence: float = 60.0) -> Dict:
    """
    OCR with quality validation
    
    Args:
        pdf_path: Path to PDF
        language: Language code
        min_confidence: Minimum acceptable confidence
        
    Returns:
        Dict with text, confidence, and pass/fail status
    """
    service = OCRService()
    result = service.process_pdf(pdf_path, language=language)
    
    return {
        "text": result.text,
        "confidence": result.confidence,
        "quality_check": "pass" if result.confidence >= min_confidence else "fail",
        "language": result.language,
        "page_count": result.page_count,
        "warnings": result.warnings
    }
