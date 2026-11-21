"""
Insights API Router

REST endpoints for AI-powered document insights:
- Full document analysis
- Summary generation
- Sentiment analysis
- Topic extraction
- Writing suggestions
- Quality metrics
- Trending topics
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field

from backend.app.database import get_db
from backend.app.services.insight_service import get_insight_service
from backend.app.models.insight import DocumentInsight, DocumentSuggestion, TopicTag


router = APIRouter(prefix="/insights", tags=["insights"])


# Request/Response Models

class AnalyzeRequest(BaseModel):
    """Request to analyze document"""
    document_id: str = Field(..., description="Document ID")
    content: str = Field(..., description="Document content")
    force_refresh: bool = Field(False, description="Force re-analysis")


class SummaryRequest(BaseModel):
    """Request to generate summary"""
    content: str = Field(..., description="Document content")
    length: str = Field("medium", description="short/medium/long")


class SentimentRequest(BaseModel):
    """Request to analyze sentiment"""
    content: str = Field(..., description="Document content")


class TopicsRequest(BaseModel):
    """Request to extract topics"""
    content: str = Field(..., description="Document content")
    max_topics: int = Field(10, description="Max topics to extract")


class SuggestionsRequest(BaseModel):
    """Request writing suggestions"""
    content: str = Field(..., description="Document content")
    focus: str = Field("all", description="grammar/style/readability/vocabulary/all")


class SuggestionActionRequest(BaseModel):
    """Request to apply/dismiss suggestion"""
    suggestion_id: str = Field(..., description="Suggestion ID")


class InsightResponse(BaseModel):
    """Full insight response"""
    id: str
    document_id: str
    summary: dict
    sentiment: dict
    topics: dict
    quality: dict
    statistics: dict
    meta: dict


class SuggestionResponse(BaseModel):
    """Suggestion response"""
    id: str
    type: str
    severity: str
    category: Optional[str]
    original_text: str
    suggested_text: Optional[str]
    explanation: Optional[str]
    position: dict
    status: dict
    confidence: Optional[float]
    impact_score: Optional[float]
    created_at: str


class TopicResponse(BaseModel):
    """Topic tag response"""
    id: str
    name: str
    slug: str
    description: Optional[str]
    category: Optional[str]
    color: Optional[str]
    icon: Optional[str]
    statistics: dict
    source: str
    created_at: str


# Endpoints

@router.post("/analyze", response_model=InsightResponse, status_code=status.HTTP_200_OK)
async def analyze_document(
    request: AnalyzeRequest,
    db: Session = Depends(get_db)
):
    """
    Run full AI + NLP analysis on document
    
    Generates:
    - Summary (short/medium/long + key points)
    - Sentiment (score, label, tone, emotions)
    - Topics (extracted topics, categories, entities)
    - Quality metrics (readability, complexity, completeness)
    - Statistics (word count, reading time, etc)
    - Suggestions (grammar, style, readability)
    
    Results are cached for 24 hours
    """
    try:
        insight_service = get_insight_service()
        
        insight = await insight_service.analyze_document(
            db=db,
            document_id=request.document_id,
            content=request.content,
            force_refresh=request.force_refresh
        )
        
        return insight.to_dict()
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}"
        )


@router.get("/document/{document_id}", response_model=InsightResponse)
async def get_document_insights(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Get cached insights for document
    
    Returns 404 if no insights exist yet
    """
    insight_service = get_insight_service()
    
    insight = insight_service.get_insight(db, document_id)
    
    if not insight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No insights found for this document"
        )
    
    return insight.to_dict()


@router.post("/summary")
async def generate_summary(
    request: SummaryRequest,
    db: Session = Depends(get_db)
):
    """
    Generate summary only (faster than full analysis)
    
    Lengths:
    - short: 1-2 sentences
    - medium: 3-5 sentences
    - long: full paragraph
    """
    try:
        ai_service = get_insight_service().ai_service
        
        result = await ai_service.generate_summary(
            db=db,
            content=request.content,
            length=request.length
        )
        
        return result
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Summary generation failed: {str(e)}"
        )


@router.post("/sentiment")
async def analyze_sentiment(
    request: SentimentRequest,
    db: Session = Depends(get_db)
):
    """
    Analyze sentiment and tone
    
    Returns:
    - sentiment_score: -1 (negative) to 1 (positive)
    - sentiment_label: positive/neutral/negative
    - confidence: 0-1
    - tone: professional/casual/formal/etc
    - emotions: joy, anger, sadness, fear, surprise
    """
    try:
        ai_service = get_insight_service().ai_service
        
        result = await ai_service.analyze_sentiment(
            db=db,
            content=request.content
        )
        
        return result
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sentiment analysis failed: {str(e)}"
        )


@router.post("/topics")
async def extract_topics(
    request: TopicsRequest,
    db: Session = Depends(get_db)
):
    """
    Extract topics and categories
    
    Returns:
    - topics: Main topics
    - categories: Document categories
    - entities: Named entities (people, places, orgs)
    - keywords: Top keywords
    """
    try:
        ai_service = get_insight_service().ai_service
        
        result = await ai_service.extract_topics(
            db=db,
            content=request.content,
            max_topics=request.max_topics
        )
        
        return result
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Topic extraction failed: {str(e)}"
        )


@router.post("/suggestions", response_model=List[SuggestionResponse])
async def get_suggestions(
    request: SuggestionsRequest,
    db: Session = Depends(get_db)
):
    """
    Get writing suggestions
    
    Focus types:
    - grammar: Grammar, spelling, punctuation
    - style: Writing style, clarity
    - readability: Sentence complexity
    - vocabulary: Word choice
    - all: Everything
    """
    try:
        ai_service = get_insight_service().ai_service
        
        result = await ai_service.get_suggestions(
            db=db,
            content=request.content,
            focus=request.focus
        )
        
        return result
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Suggestion generation failed: {str(e)}"
        )


@router.get("/document/{document_id}/suggestions", response_model=List[SuggestionResponse])
async def get_document_suggestions(
    document_id: str,
    suggestion_type: Optional[str] = Query(None, description="Filter by type"),
    include_applied: bool = Query(False, description="Include applied suggestions"),
    db: Session = Depends(get_db)
):
    """
    Get suggestions for document
    
    Query params:
    - suggestion_type: Filter by grammar/style/readability/vocabulary
    - include_applied: Include already applied suggestions
    """
    insight_service = get_insight_service()
    
    suggestions = insight_service.get_suggestions(
        db=db,
        document_id=document_id,
        suggestion_type=suggestion_type,
        include_applied=include_applied
    )
    
    return [s.to_dict() for s in suggestions]


@router.post("/suggestions/{suggestion_id}/apply")
async def apply_suggestion(
    suggestion_id: str,
    db: Session = Depends(get_db)
):
    """
    Mark suggestion as applied
    """
    insight_service = get_insight_service()
    
    suggestion = insight_service.apply_suggestion(db, suggestion_id)
    
    if not suggestion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suggestion not found"
        )
    
    return {"success": True, "suggestion": suggestion.to_dict()}


@router.post("/suggestions/{suggestion_id}/dismiss")
async def dismiss_suggestion(
    suggestion_id: str,
    db: Session = Depends(get_db)
):
    """
    Mark suggestion as dismissed
    """
    insight_service = get_insight_service()
    
    suggestion = insight_service.dismiss_suggestion(db, suggestion_id)
    
    if not suggestion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suggestion not found"
        )
    
    return {"success": True, "suggestion": suggestion.to_dict()}


@router.get("/quality/{document_id}")
async def get_quality_metrics(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Get quality metrics for document
    
    Returns:
    - overall_quality: 0-100
    - readability_score: Flesch-Kincaid grade
    - complexity_score: 0-100
    - completeness_score: 0-100
    - seo_score: 0-100
    - engagement_score: 0-100
    """
    insight_service = get_insight_service()
    
    insight = insight_service.get_insight(db, document_id)
    
    if not insight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No insights found"
        )
    
    return insight.to_dict()["quality"]


@router.post("/refresh/{document_id}")
async def refresh_insights(
    document_id: str,
    content: str,
    db: Session = Depends(get_db)
):
    """
    Force refresh insights (bypass cache)
    """
    try:
        insight_service = get_insight_service()
        
        insight = await insight_service.analyze_document(
            db=db,
            document_id=document_id,
            content=content,
            force_refresh=True
        )
        
        return {
            "success": True,
            "message": "Insights refreshed",
            "insight": insight.to_dict()
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Refresh failed: {str(e)}"
        )


@router.get("/topics/trending", response_model=List[TopicResponse])
async def get_trending_topics(
    limit: int = Query(20, description="Max topics to return"),
    db: Session = Depends(get_db)
):
    """
    Get trending topics across workspace
    
    Sorted by document count and recent usage
    """
    insight_service = get_insight_service()
    
    topics = insight_service.get_trending_topics(db, limit)
    
    return [t.to_dict() for t in topics]


@router.get("/statistics/{document_id}")
async def get_document_statistics(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Get quick statistics for document
    
    Returns:
    - has_insights: Whether insights exist
    - quality_score: Overall quality
    - sentiment_label: Sentiment
    - word_count: Word count
    - reading_time_minutes: Reading time
    - topic_count: Number of topics
    - pending_suggestions: Pending suggestions
    - last_analyzed: Last analysis timestamp
    """
    insight_service = get_insight_service()
    
    stats = insight_service.get_document_statistics(db, document_id)
    
    return stats


@router.post("/batch")
async def batch_analyze(
    document_ids: List[str],
    db: Session = Depends(get_db)
):
    """
    Get insights for multiple documents
    
    Returns cached insights only (no new analysis)
    """
    insight_service = get_insight_service()
    
    results = []
    for doc_id in document_ids[:50]:  # Limit to 50
        insight = insight_service.get_insight(db, doc_id)
        if insight:
            results.append(insight.to_dict())
    
    return {
        "total": len(results),
        "insights": results
    }
