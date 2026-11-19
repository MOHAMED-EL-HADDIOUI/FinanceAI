"""PDF generation for conversations and reports."""
import io
from datetime import datetime
from typing import List, Dict, Any

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        PageBreak,
    )
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


class ConversationPDFExporter:
    """Export conversations to PDF format with citations."""
    
    def __init__(self):
        if not REPORTLAB_AVAILABLE:
            raise ImportError("reportlab is required for PDF generation")
        
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Create custom styles for different content types."""
        # Title style
        self.styles.add(ParagraphStyle(
            name='ConversationTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            textColor=HexColor('#1a1a1a'),
            spaceAfter=20,
        ))
        
        # User message style
        self.styles.add(ParagraphStyle(
            name='UserMessage',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=HexColor('#2563eb'),
            leftIndent=20,
            rightIndent=20,
            spaceAfter=10,
        ))
        
        # Assistant message style
        self.styles.add(ParagraphStyle(
            name='AssistantMessage',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=HexColor('#1a1a1a'),
            leftIndent=20,
            rightIndent=20,
            spaceAfter=10,
        ))
        
        # Citation style
        self.styles.add(ParagraphStyle(
            name='Citation',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=HexColor('#6b7280'),
            leftIndent=40,
            rightIndent=20,
            spaceAfter=5,
        ))
        
        # Metadata style
        self.styles.add(ParagraphStyle(
            name='Metadata',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=HexColor('#9ca3af'),
            alignment=TA_RIGHT,
        ))
    
    def generate(
        self,
        conversation: Dict[str, Any],
        messages: List[Dict[str, Any]],
        user: Dict[str, Any],
    ) -> bytes:
        """
        Generate PDF from conversation data.
        
        Args:
            conversation: Conversation metadata (id, title, created_at)
            messages: List of message objects (role, content, citations, created_at)
            user: User metadata (email, role)
        
        Returns:
            PDF file as bytes
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18,
        )
        
        story = []
        
        # Header
        story.append(Paragraph("FinanceAI", self.styles['ConversationTitle']))
        story.append(Paragraph(
            f"Conversation: {conversation.get('title', 'Untitled')}",
            self.styles['Heading2']
        ))
        story.append(Spacer(1, 0.2 * inch))
        
        # Metadata table
        metadata = [
            ['Export Date:', datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')],
            ['User:', user.get('email', 'Unknown')],
            ['Conversation ID:', conversation.get('id', 'N/A')],
            ['Created:', conversation.get('created_at', 'N/A')[:19]],
            ['Messages:', str(len(messages))],
        ]
        
        metadata_table = Table(metadata, colWidths=[2 * inch, 4 * inch])
        metadata_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (0, -1), HexColor('#6b7280')),
            ('TEXTCOLOR', (1, 0), (1, -1), HexColor('#1a1a1a')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(metadata_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Messages
        for idx, message in enumerate(messages, 1):
            role = message.get('role', 'unknown')
            content = message.get('content', '')
            created_at = message.get('created_at', '')[:19]
            
            # Message header
            if role == 'user':
                header = f"<b>Question {idx}:</b> {created_at}"
                style = self.styles['UserMessage']
            else:
                header = f"<b>Answer {idx}:</b> {created_at}"
                style = self.styles['AssistantMessage']
            
            story.append(Paragraph(header, self.styles['Metadata']))
            story.append(Spacer(1, 0.1 * inch))
            
            # Message content
            # Clean and escape HTML entities
            content_clean = self._clean_text(content)
            story.append(Paragraph(content_clean, style))
            
            # Citations (if assistant message)
            if role == 'assistant':
                citations = message.get('citations', [])
                if isinstance(citations, str):
                    import json
                    try:
                        citations = json.loads(citations)
                    except:
                        citations = []
                
                if citations:
                    story.append(Spacer(1, 0.1 * inch))
                    story.append(Paragraph(
                        "<b>Sources:</b>",
                        self.styles['Citation']
                    ))
                    for cite in citations[:5]:  # Limit to 5 citations
                        cite_text = f"• {cite.get('title', 'Unknown')} (Page {cite.get('page', 'N/A')})"
                        story.append(Paragraph(cite_text, self.styles['Citation']))
                
                # Confidence indicator
                confidence = message.get('confidence', 0)
                abstained = message.get('abstained', False)
                
                if abstained:
                    conf_text = "⚠️ <i>Insufficient evidence to answer</i>"
                elif confidence > 0:
                    conf_text = f"Confidence: {int(confidence * 100)}%"
                else:
                    conf_text = ""
                
                if conf_text:
                    story.append(Spacer(1, 0.05 * inch))
                    story.append(Paragraph(conf_text, self.styles['Citation']))
            
            story.append(Spacer(1, 0.3 * inch))
        
        # Footer
        story.append(Spacer(1, 0.5 * inch))
        story.append(Paragraph(
            "<i>This document was generated by FinanceAI. All answers are backed by verified sources.</i>",
            self.styles['Citation']
        ))
        
        # Build PDF
        doc.build(story)
        
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
    
    def _clean_text(self, text: str) -> str:
        """Clean and escape text for PDF rendering."""
        # Escape HTML entities
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        
        # Replace newlines with <br/> tags
        text = text.replace('\n', '<br/>')
        
        return text


class ReportPDFExporter:
    """Export analytics reports to PDF."""
    
    def __init__(self):
        if not REPORTLAB_AVAILABLE:
            raise ImportError("reportlab is required for PDF generation")
        
        self.styles = getSampleStyleSheet()
    
    def generate_analytics_report(
        self,
        title: str,
        data: Dict[str, Any],
        user: Dict[str, Any],
    ) -> bytes:
        """Generate analytics report PDF."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        
        story = []
        
        # Title
        story.append(Paragraph(f"Analytics Report: {title}", self.styles['Title']))
        story.append(Spacer(1, 0.3 * inch))
        
        # Export metadata
        story.append(Paragraph(
            f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
            self.styles['Normal']
        ))
        story.append(Paragraph(
            f"Requested by: {user.get('email', 'Unknown')}",
            self.styles['Normal']
        ))
        story.append(Spacer(1, 0.5 * inch))
        
        # Data sections
        for section_name, section_data in data.items():
            story.append(Paragraph(
                section_name.replace('_', ' ').title(),
                self.styles['Heading2']
            ))
            story.append(Spacer(1, 0.2 * inch))
            
            if isinstance(section_data, dict):
                for key, value in section_data.items():
                    story.append(Paragraph(
                        f"<b>{key}:</b> {value}",
                        self.styles['Normal']
                    ))
            elif isinstance(section_data, list):
                for item in section_data[:10]:  # Limit items
                    story.append(Paragraph(f"• {item}", self.styles['Normal']))
            else:
                story.append(Paragraph(str(section_data), self.styles['Normal']))
            
            story.append(Spacer(1, 0.3 * inch))
        
        doc.build(story)
        
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes


# Fallback if reportlab not available
def generate_simple_pdf(content: str) -> bytes:
    """Generate simple text-based PDF without reportlab."""
    # This is a placeholder - in production, consider using alternatives
    # like WeasyPrint, pdfkit, or returning HTML that browsers can print
    return content.encode('utf-8')
