"""
Insight Service

Orchestrates AI and NLP services to generate complete document insights
Manages DocumentInsight database records
"""

import hashlib
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc

from backend.app.models.insight import DocumentInsight, DocumentSuggestion, TopicTag
from backend.app.services.ai_service import get_ai_service
from backend.app.services.nlp_service import get_nlp_service


class InsightService:
    """
    Orchestrate document insights generation
    
    Combines:
    - AI Service (OpenAI GPT-4) for high-level insights
    - NLP Service (spaCy) for fast local processing
    - Caching strategy to minimize costs
    """
    
    def __init__(self):
        self.ai_service = get_ai_service()
        self.nlp_service = get_nlp_service()
        self.cache_ttl_hours = 24
    
    def _get_content_hash(self, content: str) -> str:
        """Generate SHA-256 hash of content"""
        return hashlib.sha256(content.encode()).hexdigest()
    
    async def analyze_document(
        self,
        db: Session,
        document_id: str,
        content: str,
        force_refresh: bool = False
    ) -> DocumentInsight:
        """
        Analyze document and create/update insights
        
        Args:
            db: Database session
            document_id: Document ID
            content: Document content
            force_refresh: Force re-analysis even if cached
        
        Returns:
            DocumentInsight instance
        """
        content_hash = self._get_content_hash(content)
        
        # Check if insights exist and are fresh
        existing = db.query(DocumentInsight).filter_by(document_id=document_id).first()
        
        if existing and not force_refresh and not existing.needs_refresh(content_hash):
            # Return cached insights
            return existing
        
        # Run analysis
        start_time = datetime.utcnow()
        
        # Run AI and NLP analysis in parallel
        ai_results = await self.ai_service.analyze_full_document(db, content)
        nlp_results = self.nlp_service.analyze_full_text(content)
        
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Extract results
        summary_data = ai_results.get("summary", {})
        sentiment_data = ai_results.get("sentiment", {})
        topics_data = ai_results.get("topics", {})
        quality_data = ai_results.get("quality", {})
        suggestions_data = ai_results.get("suggestions", [])
        
        readability_data = nlp_results.get("readability", {})
        complexity_data = nlp_results.get("complexity", {})
        stats_data = nlp_results.get("statistics", {})
        keywords_data = nlp_results.get("keywords", {})
        entities_data = nlp_results.get("entities", {})
        
        # Calculate overall quality score
        quality_score = self._calculate_overall_quality(
            quality_data.get("overall_quality", 50),
            readability_data.get("flesch_reading_ease", 50),
            complexity_data.get("complexity_score", 50)
        )
        
        # Merge topics and keywords
        all_topics = list(set(
            topics_data.get("topics", []) + 
            list(keywords_data.keys())[:5]
        ))[:10]
        
        # Merge entities
        merged_entities = {
            "people": entities_data.get("people", [])[:10],
            "places": entities_data.get("places", [])[:10],
            "organizations": entities_data.get("organizations", [])[:10]
        }
        
        # Create or update insight
        if existing:
            # Update existing
            insight = existing
            insight.content_hash = content_hash
            insight.analyzed_at = datetime.utcnow()
            insight.expires_at = datetime.utcnow() + timedelta(hours=self.cache_ttl_hours)
        else:
            # Create new
            insight = DocumentInsight(
                document_id=document_id,
                content_hash=content_hash,
                expires_at=datetime.utcnow() + timedelta(hours=self.cache_ttl_hours)
            )
            db.add(insight)
        
        # Update summary fields
        insight.summary_short = summary_data.get("summary", "")[:500]
        insight.summary_medium = summary_data.get("summary", "")
        insight.summary_long = summary_data.get("summary", "")
        insight.key_points = summary_data.get("key_points", [])
        
        # Update sentiment fields
        insight.sentiment_score = sentiment_data.get("sentiment_score", 0.0)
        insight.sentiment_label = sentiment_data.get("sentiment_label", "neutral")
        insight.sentiment_confidence = sentiment_data.get("confidence", 0.5)
        insight.tone = sentiment_data.get("tone", "informative")
        insight.emotions = sentiment_data.get("emotions", {})
        
        # Update topics fields
        insight.topics = all_topics
        insight.categories = topics_data.get("categories", [])
        insight.entities = merged_entities
        insight.keywords = list(keywords_data.keys())[:20]
        
        # Update quality fields
        insight.quality_score = quality_score
        insight.readability_score = readability_data.get("flesch_kincaid_grade", 0.0)
        insight.complexity_score = complexity_data.get("complexity_score", 0.0)
        insight.completeness_score = quality_data.get("completeness", 50.0)
        insight.seo_score = quality_data.get("seo_score", 50.0)
        insight.engagement_score = quality_data.get("engagement", 50.0)
        
        # Update statistics
        insight.word_count = stats_data.get("word_count", 0)
        insight.sentence_count = stats_data.get("sentence_count", 0)
        insight.paragraph_count = stats_data.get("paragraph_count", 0)
        insight.reading_time_minutes = stats_data.get("reading_time_minutes", 0)
        insight.avg_sentence_length = complexity_data.get("avg_sentence_length", 0.0)
        insight.vocabulary_richness = complexity_data.get("lexical_diversity", 0.0)
        
        # Update metadata
        insight.model_version = "gpt-4-turbo"
        insight.processing_time_ms = int(processing_time)
        
        db.commit()
        db.refresh(insight)
        
        # Create suggestions
        await self._create_suggestions(db, insight.id, suggestions_data)
        
        # Update topic tags
        await self._update_topic_tags(db, all_topics)
        
        return insight
    
    def _calculate_overall_quality(
        self,
        ai_quality: float,
        readability: float,
        complexity: float
    ) -> float:
        """
        Calculate overall quality score from multiple metrics
        
        Args:
            ai_quality: AI-assessed quality (0-100)
            readability: Flesch reading ease (0-100)
            complexity: Complexity score (0-100, lower is better)
        
        Returns:
            Overall quality score (0-100)
        """
        # Normalize readability (0-100 scale, higher is better)
        normalized_readability = min(100, max(0, readability))
        
        # Invert complexity (lower complexity = higher quality)
        normalized_complexity = 100 - min(100, max(0, complexity))
        
        # Weighted average
        overall = (
            ai_quality * 0.5 +
            normalized_readability * 0.25 +
            normalized_complexity * 0.25
        )
        
        return round(overall, 2)
    
    async def _create_suggestions(
        self,
        db: Session,
        insight_id: str,
        suggestions_data: List[Dict]
    ):
        """Create DocumentSuggestion records"""
        # Delete old suggestions
        db.query(DocumentSuggestion).filter_by(insight_id=insight_id).delete()
        
        # Create new suggestions
        for idx, sug in enumerate(suggestions_data[:20]):  # Limit to 20
            suggestion = DocumentSuggestion(
                insight_id=insight_id,
                suggestion_type=sug.get("type", "style"),
                severity=sug.get("severity", "info"),
                category=sug.get("category"),
                original_text=sug.get("original", ""),
                suggested_text=sug.get("suggested"),
                explanation=sug.get("explanation", ""),
                position_start=sug.get("position", idx * 100),
                position_end=sug.get("position", idx * 100) + len(sug.get("original", "")),
                confidence=0.8,
                impact_score=0.5
            )
            db.add(suggestion)
        
        db.commit()
    
    async def _update_topic_tags(self, db: Session, topics: List[str]):
        """Update or create topic tags"""
        for topic in topics:
            slug = topic.lower().replace(" ", "-").replace("_", "-")
            
            # Check if tag exists
            tag = db.query(TopicTag).filter_by(slug=slug).first()
            
            if tag:
                # Update count
                tag.document_count += 1
                tag.last_used_at = datetime.utcnow()
            else:
                # Create new tag
                tag = TopicTag(
                    name=topic,
                    slug=slug,
                    document_count=1,
                    source="ai",
                    last_used_at=datetime.utcnow()
                )
                db.add(tag)
        
        db.commit()
    
    def get_insight(
        self,
        db: Session,
        document_id: str
    ) -> Optional[DocumentInsight]:
        """
        Get cached insights for document
        
        Args:
            db: Database session
            document_id: Document ID
        
        Returns:
            DocumentInsight or None
        """
        return db.query(DocumentInsight).filter_by(document_id=document_id).first()
    
    def get_suggestions(
        self,
        db: Session,
        document_id: str,
        suggestion_type: Optional[str] = None,
        include_applied: bool = False
    ) -> List[DocumentSuggestion]:
        """
        Get suggestions for document
        
        Args:
            db: Database session
            document_id: Document ID
            suggestion_type: Filter by type (grammar/style/etc)
            include_applied: Include already applied suggestions
        
        Returns:
            List of DocumentSuggestion
        """
        insight = self.get_insight(db, document_id)
        if not insight:
            return []
        
        query = db.query(DocumentSuggestion).filter_by(insight_id=insight.id)
        
        if suggestion_type:
            query = query.filter_by(suggestion_type=suggestion_type)
        
        if not include_applied:
            query = query.filter_by(applied=False, dismissed=False)
        
        return query.all()
    
    def apply_suggestion(
        self,
        db: Session,
        suggestion_id: str
    ) -> DocumentSuggestion:
        """
        Mark suggestion as applied
        
        Args:
            db: Database session
            suggestion_id: Suggestion ID
        
        Returns:
            Updated DocumentSuggestion
        """
        suggestion = db.query(DocumentSuggestion).filter_by(id=suggestion_id).first()
        if suggestion:
            suggestion.applied = True
            suggestion.applied_at = datetime.utcnow()
            db.commit()
            db.refresh(suggestion)
        
        return suggestion
    
    def dismiss_suggestion(
        self,
        db: Session,
        suggestion_id: str
    ) -> DocumentSuggestion:
        """
        Mark suggestion as dismissed
        
        Args:
            db: Database session
            suggestion_id: Suggestion ID
        
        Returns:
            Updated DocumentSuggestion
        """
        suggestion = db.query(DocumentSuggestion).filter_by(id=suggestion_id).first()
        if suggestion:
            suggestion.dismissed = True
            suggestion.dismissed_at = datetime.utcnow()
            db.commit()
            db.refresh(suggestion)
        
        return suggestion
    
    def get_trending_topics(
        self,
        db: Session,
        limit: int = 20
    ) -> List[TopicTag]:
        """
        Get trending topics across workspace
        
        Args:
            db: Database session
            limit: Max topics to return
        
        Returns:
            List of TopicTag
        """
        return db.query(TopicTag)\
            .order_by(desc(TopicTag.document_count), desc(TopicTag.last_used_at))\
            .limit(limit)\
            .all()
    
    def get_document_statistics(
        self,
        db: Session,
        document_id: str
    ) -> Dict:
        """
        Get quick statistics for document
        
        Args:
            db: Database session
            document_id: Document ID
        
        Returns:
            Dict with statistics
        """
        insight = self.get_insight(db, document_id)
        
        if not insight:
            return {
                "has_insights": False
            }
        
        suggestions = self.get_suggestions(db, document_id, include_applied=False)
        
        return {
            "has_insights": True,
            "quality_score": insight.quality_score,
            "sentiment_label": insight.sentiment_label,
            "word_count": insight.word_count,
            "reading_time_minutes": insight.reading_time_minutes,
            "topic_count": len(insight.topics or []),
            "pending_suggestions": len(suggestions),
            "last_analyzed": insight.analyzed_at.isoformat() if insight.analyzed_at else None
        }


# Singleton instance
_insight_service_instance: Optional[InsightService] = None


def get_insight_service() -> InsightService:
    """Get or create insight service singleton"""
    global _insight_service_instance
    
    if _insight_service_instance is None:
        _insight_service_instance = InsightService()
    
    return _insight_service_instance
