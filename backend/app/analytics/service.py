"""Analytics service for reporting and insights."""
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Conversation, Document, Message, User, Chunk


class AnalyticsService:
    """Core analytics and reporting service."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_overview(self, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive analytics overview."""
        return {
            "documents": self.get_document_stats(days),
            "queries": self.get_query_analytics(days),
            "users": self.get_user_analytics(days),
            "trending": self.get_trending_topics(7),
        }
    
    def get_document_stats(self, days: int = 30) -> Dict[str, Any]:
        """Document upload and usage trends."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        total = self.db.query(Document).count()
        recent = self.db.query(Document).filter(
            Document.created_at >= cutoff
        ).count()
        
        # By category
        by_category = self.db.query(
            Document.category,
            func.count(Document.id).label('count')
        ).group_by(Document.category).all()
        
        # By language
        by_language = self.db.query(
            Document.language,
            func.count(Document.id).label('count')
        ).group_by(Document.language).all()
        
        # By status
        by_status = self.db.query(
            Document.lifecycle_status,
            func.count(Document.id).label('count')
        ).group_by(Document.lifecycle_status).all()
        
        # Processing status
        by_processing = self.db.query(
            Document.processing_status,
            func.count(Document.id).label('count')
        ).group_by(Document.processing_status).all()
        
        return {
            "total_documents": total,
            "recent_uploads": recent,
            "growth_rate": (recent / max(1, total - recent)) * 100 if total > recent else 0,
            "by_category": [
                {"category": cat, "count": count}
                for cat, count in by_category
            ],
            "by_language": [
                {"language": lang, "count": count}
                for lang, count in by_language
            ],
            "by_status": [
                {"status": status, "count": count}
                for status, count in by_status
            ],
            "by_processing": [
                {"status": status, "count": count}
                for status, count in by_processing
            ],
        }
    
    def get_query_analytics(self, days: int = 30) -> Dict[str, Any]:
        """User query patterns and answer quality."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Total queries
        total_queries = self.db.query(Message).filter(
            Message.role == "user",
            Message.created_at >= cutoff
        ).count()
        
        # Avg confidence
        avg_confidence = self.db.query(
            func.avg(Message.confidence)
        ).filter(
            Message.role == "assistant",
            Message.created_at >= cutoff
        ).scalar() or 0
        
        # Abstention rate
        abstentions = self.db.query(Message).filter(
            Message.abstained == True,
            Message.created_at >= cutoff
        ).count()
        
        abstention_rate = (abstentions / max(1, total_queries)) * 100
        
        # By language
        queries_by_language = self.db.query(
            Message.language,
            func.count(Message.id).label('count')
        ).filter(
            Message.role == "user",
            Message.created_at >= cutoff
        ).group_by(Message.language).all()
        
        # Conversations created
        conversations_created = self.db.query(Conversation).filter(
            Conversation.created_at >= cutoff
        ).count()
        
        # Average messages per conversation
        avg_msgs_per_conv = total_queries / max(1, conversations_created)
        
        return {
            "total_queries": total_queries,
            "avg_confidence": float(avg_confidence),
            "abstention_rate": float(abstention_rate),
            "conversations_created": conversations_created,
            "avg_messages_per_conversation": float(avg_msgs_per_conv),
            "queries_by_language": [
                {"language": lang, "count": count}
                for lang, count in queries_by_language
            ],
        }
    
    def get_user_analytics(self, days: int = 30) -> Dict[str, Any]:
        """User activity and engagement."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Total users
        total_users = self.db.query(User).count()
        
        # Active users (users who queried in period)
        active_users = self.db.query(func.count(func.distinct(Conversation.user_id))).filter(
            Conversation.created_at >= cutoff
        ).scalar() or 0
        
        # By role
        users_by_role = self.db.query(
            User.role,
            func.count(User.id).label('count')
        ).group_by(User.role).all()
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "engagement_rate": (active_users / max(1, total_users)) * 100,
            "users_by_role": [
                {"role": role, "count": count}
                for role, count in users_by_role
            ],
        }
    
    def get_trending_topics(self, days: int = 7) -> List[Dict[str, Any]]:
        """Identify trending topics from recent queries."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        messages = self.db.query(Message.content).filter(
            Message.role == "user",
            Message.created_at >= cutoff
        ).all()
        
        if not messages:
            return []
        
        # Simple keyword frequency (future: use NLP)
        keywords = {}
        stopwords = {
            'le', 'la', 'les', 'de', 'du', 'des', 'un', 'une', 'et', 'est', 'pour', 'dans',
            'que', 'qui', 'quoi', 'comment', 'où', 'quand', 'pourquoi',
            'the', 'a', 'an', 'and', 'is', 'for', 'in', 'what', 'how', 'where', 'when', 'why',
        }
        
        for msg_tuple in messages:
            msg_content = msg_tuple[0]
            words = msg_content.lower().split()
            for word in words:
                # Clean word
                word = ''.join(c for c in word if c.isalnum())
                if len(word) > 4 and word not in stopwords:
                    keywords[word] = keywords.get(word, 0) + 1
        
        # Sort by frequency
        sorted_keywords = sorted(keywords.items(), key=lambda x: x[1], reverse=True)
        
        return [
            {"keyword": k, "count": v}
            for k, v in sorted_keywords[:15]
        ]
    
    def get_document_trends(self, days: int = 90) -> List[Dict[str, Any]]:
        """Time-series document upload trends."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Group by date
        results = self.db.query(
            func.date(Document.created_at).label('date'),
            func.count(Document.id).label('count')
        ).filter(
            Document.created_at >= cutoff
        ).group_by(func.date(Document.created_at)).order_by('date').all()
        
        return [
            {"date": str(date), "count": count}
            for date, count in results
        ]
    
    def get_query_trends(self, days: int = 90) -> List[Dict[str, Any]]:
        """Time-series query trends."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        results = self.db.query(
            func.date(Message.created_at).label('date'),
            func.count(Message.id).label('count')
        ).filter(
            Message.role == "user",
            Message.created_at >= cutoff
        ).group_by(func.date(Message.created_at)).order_by('date').all()
        
        return [
            {"date": str(date), "count": count}
            for date, count in results
        ]
    
    def get_confidence_distribution(self) -> Dict[str, Any]:
        """Distribution of answer confidence scores."""
        # Group by confidence ranges
        messages = self.db.query(Message.confidence).filter(
            Message.role == "assistant",
            Message.confidence > 0
        ).all()
        
        if not messages:
            return {"ranges": []}
        
        ranges = {
            "0-20%": 0,
            "20-40%": 0,
            "40-60%": 0,
            "60-80%": 0,
            "80-100%": 0,
        }
        
        for (conf,) in messages:
            if conf < 0.2:
                ranges["0-20%"] += 1
            elif conf < 0.4:
                ranges["20-40%"] += 1
            elif conf < 0.6:
                ranges["40-60%"] += 1
            elif conf < 0.8:
                ranges["60-80%"] += 1
            else:
                ranges["80-100%"] += 1
        
        return {
            "ranges": [
                {"range": k, "count": v}
                for k, v in ranges.items()
            ]
        }
    
    def get_popular_documents(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Most cited documents (proxy for popularity)."""
        # Count citations from messages
        all_messages = self.db.query(Message.citations).filter(
            Message.role == "assistant",
            Message.citations != "[]"
        ).all()
        
        doc_citation_count = {}
        
        for (citations_str,) in all_messages:
            try:
                citations = json.loads(citations_str)
                for cite in citations:
                    doc_id = cite.get('document_id')
                    if doc_id:
                        doc_citation_count[doc_id] = doc_citation_count.get(doc_id, 0) + 1
            except:
                continue
        
        # Get top documents
        top_doc_ids = sorted(doc_citation_count.items(), key=lambda x: x[1], reverse=True)[:limit]
        
        results = []
        for doc_id, citation_count in top_doc_ids:
            doc = self.db.get(Document, doc_id)
            if doc:
                results.append({
                    "document_id": doc_id,
                    "title": doc.title,
                    "category": doc.category,
                    "language": doc.language,
                    "citation_count": citation_count,
                })
        
        return results
    
    def get_budget_variance_analysis(
        self,
        category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze budget variance (placeholder for structured data extraction).
        
        In production, this would extract structured budget data from documents.
        """
        # Placeholder structure
        return {
            "category": category or "All",
            "planned": 0,
            "actual": 0,
            "variance": 0,
            "variance_pct": 0,
            "trend": "stable",  # up, down, stable
            "note": "Structured data extraction not yet implemented"
        }
    
    def export_analytics_report(
        self,
        report_type: str,
        days: int = 30,
        format: str = "pdf"
    ) -> bytes:
        """Export analytics report in specified format."""
        data = {
            "documents": self.get_document_stats(days),
            "queries": self.get_query_analytics(days),
            "users": self.get_user_analytics(days),
            "trending": self.get_trending_topics(7),
            "confidence_distribution": self.get_confidence_distribution(),
            "popular_documents": self.get_popular_documents(10),
        }
        
        if format == "pdf":
            from app.exports.pdf_generator import ReportPDFExporter
            exporter = ReportPDFExporter()
            return exporter.generate_analytics_report(
                title=f"Analytics Report - Last {days} days",
                data=data,
                user={"email": "admin", "role": "ADMIN"}
            )
        elif format == "excel":
            from app.exports.excel_generator import AnalyticsExcelExporter
            exporter = AnalyticsExcelExporter()
            return exporter.generate(
                title=f"Analytics Report - Last {days} days",
                data=data,
                user={"email": "admin", "role": "ADMIN"}
            )
        else:
            raise ValueError(f"Unsupported format: {format}")
