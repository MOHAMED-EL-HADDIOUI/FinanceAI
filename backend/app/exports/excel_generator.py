"""Excel generation for analytics and reports."""
import io
from datetime import datetime
from typing import List, Dict, Any

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class AnalyticsExcelExporter:
    """Export analytics data to Excel format."""
    
    def __init__(self):
        if not OPENPYXL_AVAILABLE:
            raise ImportError("openpyxl is required for Excel generation")
    
    def generate(
        self,
        title: str,
        data: Dict[str, Any],
        user: Dict[str, Any],
    ) -> bytes:
        """
        Generate Excel file from analytics data.
        
        Args:
            title: Report title
            data: Dictionary of data sections
            user: User metadata
        
        Returns:
            Excel file as bytes
        """
        wb = Workbook()
        
        # Remove default sheet
        wb.remove(wb.active)
        
        # Create summary sheet
        self._create_summary_sheet(wb, title, data, user)
        
        # Create data sheets for each section
        for section_name, section_data in data.items():
            if isinstance(section_data, (list, dict)):
                self._create_data_sheet(wb, section_name, section_data)
        
        # Save to bytes
        buffer = io.BytesIO()
        wb.save(buffer)
        excel_bytes = buffer.getvalue()
        buffer.close()
        
        return excel_bytes
    
    def _create_summary_sheet(
        self,
        wb: Workbook,
        title: str,
        data: Dict[str, Any],
        user: Dict[str, Any],
    ):
        """Create summary overview sheet."""
        ws = wb.create_sheet("Summary", 0)
        
        # Title
        ws['A1'] = title
        ws['A1'].font = Font(size=18, bold=True)
        ws.merge_cells('A1:D1')
        
        # Metadata
        row = 3
        metadata = [
            ['Generated:', datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')],
            ['Requested by:', user.get('email', 'Unknown')],
            ['User Role:', user.get('role', 'Unknown')],
        ]
        
        for label, value in metadata:
            ws[f'A{row}'] = label
            ws[f'B{row}'] = value
            ws[f'A{row}'].font = Font(bold=True)
            row += 1
        
        row += 2
        
        # Summary statistics
        ws[f'A{row}'] = 'Overview'
        ws[f'A{row}'].font = Font(size=14, bold=True)
        row += 1
        
        for section_name, section_data in data.items():
            ws[f'A{row}'] = section_name.replace('_', ' ').title()
            
            if isinstance(section_data, dict):
                ws[f'B{row}'] = f"{len(section_data)} items"
            elif isinstance(section_data, list):
                ws[f'B{row}'] = f"{len(section_data)} records"
            else:
                ws[f'B{row}'] = str(section_data)
            
            row += 1
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[column_letter].width = min(max_length + 2, 50)
    
    def _create_data_sheet(
        self,
        wb: Workbook,
        section_name: str,
        section_data: Any,
    ):
        """Create data sheet for a specific section."""
        # Clean sheet name (max 31 chars, no special chars)
        sheet_name = section_name.replace('_', ' ').title()[:31]
        ws = wb.create_sheet(sheet_name)
        
        # Header styling
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        if isinstance(section_data, list) and section_data:
            # List of dictionaries
            if isinstance(section_data[0], dict):
                # Headers
                headers = list(section_data[0].keys())
                for col_idx, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col_idx, value=header.replace('_', ' ').title())
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.border = border
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                
                # Data rows
                for row_idx, item in enumerate(section_data, 2):
                    for col_idx, key in enumerate(headers, 1):
                        value = item.get(key, '')
                        cell = ws.cell(row=row_idx, column=col_idx, value=value)
                        cell.border = border
            
            # List of primitives
            else:
                ws['A1'] = 'Value'
                ws['A1'].fill = header_fill
                ws['A1'].font = header_font
                ws['A1'].border = border
                
                for row_idx, value in enumerate(section_data, 2):
                    cell = ws.cell(row=row_idx, column=1, value=value)
                    cell.border = border
        
        elif isinstance(section_data, dict):
            # Dictionary - key-value pairs
            ws['A1'] = 'Key'
            ws['B1'] = 'Value'
            ws['A1'].fill = header_fill
            ws['B1'].fill = header_fill
            ws['A1'].font = header_font
            ws['B1'].font = header_font
            ws['A1'].border = border
            ws['B1'].border = border
            
            for row_idx, (key, value) in enumerate(section_data.items(), 2):
                ws.cell(row=row_idx, column=1, value=str(key)).border = border
                ws.cell(row=row_idx, column=2, value=str(value)).border = border
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[column_letter].width = min(max_length + 2, 50)
        
        # Freeze header row
        ws.freeze_panes = 'A2'


class ConversationExcelExporter:
    """Export conversations to Excel format."""
    
    def __init__(self):
        if not OPENPYXL_AVAILABLE:
            raise ImportError("openpyxl is required for Excel generation")
    
    def generate(
        self,
        conversation: Dict[str, Any],
        messages: List[Dict[str, Any]],
        user: Dict[str, Any],
    ) -> bytes:
        """Generate Excel from conversation data."""
        wb = Workbook()
        ws = wb.active
        ws.title = "Conversation"
        
        # Header
        ws['A1'] = conversation.get('title', 'Untitled Conversation')
        ws['A1'].font = Font(size=16, bold=True)
        ws.merge_cells('A1:E1')
        
        # Metadata
        ws['A3'] = 'Export Date:'
        ws['B3'] = datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
        ws['A4'] = 'User:'
        ws['B4'] = user.get('email', 'Unknown')
        
        # Message table headers
        headers = ['#', 'Role', 'Content', 'Confidence', 'Abstained', 'Created At']
        header_row = 6
        
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col_idx, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')
        
        # Messages
        for idx, message in enumerate(messages, 1):
            row = header_row + idx
            ws.cell(row=row, column=1, value=idx)
            ws.cell(row=row, column=2, value=message.get('role', ''))
            ws.cell(row=row, column=3, value=message.get('content', ''))
            ws.cell(row=row, column=4, value=f"{message.get('confidence', 0):.2%}")
            ws.cell(row=row, column=5, value='Yes' if message.get('abstained') else 'No')
            ws.cell(row=row, column=6, value=message.get('created_at', '')[:19])
        
        # Auto-adjust widths
        ws.column_dimensions['A'].width = 5
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 60
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 20
        
        # Save
        buffer = io.BytesIO()
        wb.save(buffer)
        excel_bytes = buffer.getvalue()
        buffer.close()
        
        return excel_bytes


def generate_csv_export(data: List[Dict[str, Any]]) -> bytes:
    """Simple CSV export fallback."""
    import csv
    
    if not data:
        return b""
    
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
    
    return buffer.getvalue().encode('utf-8')
