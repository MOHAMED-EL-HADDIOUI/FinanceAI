"""
AI Service

OpenAI GPT-4 integration for document intelligence:
- Summary generation (short/medium/long)
- Sentiment analysis with emotions
- Topic extraction
- Writing suggestions
- Quality assessment

Includes caching, rate limiting, and error handling
"""

import hashlib
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import asyncio
from openai import AsyncOpenAI
import os
from sqlalchemy.orm import Session

from backend.app.models.insight import InsightCache


class AIService:
    """
    AI-powered document analysis using OpenAI GPT-4
    
    Features:
    - Automatic caching to reduce API costs
    - Rate limiting to prevent quota exhaustion
    - Fallback error handling
    - Configurable model selection
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4-turbo-preview"):
        """
        Initialize AI service
        
        Args:
            api_key: OpenAI API key (defaults to env var)
            model: Model to use (gpt-4-turbo-preview, gpt-3.5-turbo, etc)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not provided")
        
        self.client = AsyncOpenAI(api_key=self.api_key)
        self.model = model
        
        # Cache TTL (24 hours)
        self.cache_ttl_hours = 24
        
        # Rate limiting (requests per minute)
        self.rate_limit = 50
        self._request_times: List[float] = []
    
    async def _check_rate_limit(self):
        """Check and enforce rate limiting"""
        now = datetime.now().timestamp()
        
        # Remove requests older than 1 minute
        self._request_times = [t for t in self._request_times if now - t < 60]
        
        # Check if we're at the limit
        if len(self._request_times) >= self.rate_limit:
            # Wait until the oldest request is 60 seconds old
            wait_time = 60 - (now - self._request_times[0])
            if wait_time > 0:
                await asyncio.sleep(wait_time)
        
        # Record this request
        self._request_times.append(now)
    
    def _get_content_hash(self, content: str) -> str:
        """Generate SHA-256 hash of content for caching"""
        return hashlib.sha256(content.encode()).hexdigest()
    
    async def _get_cached_result(
        self,
        db: Session,
        content_hash: str,
        insight_type: str
    ) -> Optional[Dict]:
        """
        Get cached result if available and not expired
        
        Args:
            db: Database session
            content_hash: Content hash
            insight_type: Type of insight (summary/sentiment/topics/etc)
        
        Returns:
            Cached result or None
        """
        cache_key = InsightCache.generate_cache_key(content_hash, insight_type)
        
        cache_entry = db.query(InsightCache).filter_by(cache_key=cache_key).first()
        
        if cache_entry and not cache_entry.is_expired():
            # Update hit count
            cache_entry.increment_hit()
            db.commit()
            return cache_entry.result
        
        return None
    
    async def _set_cache_result(
        self,
        db: Session,
        content_hash: str,
        insight_type: str,
        result: Dict
    ):
        """
        Store result in cache
        
        Args:
            db: Database session
            content_hash: Content hash
            insight_type: Type of insight
            result: Result to cache
        """
        cache_key = InsightCache.generate_cache_key(content_hash, insight_type)
        expires_at = datetime.utcnow() + timedelta(hours=self.cache_ttl_hours)
        
        # Check if cache entry exists
        cache_entry = db.query(InsightCache).filter_by(cache_key=cache_key).first()
        
        if cache_entry:
            # Update existing
            cache_entry.result = result
            cache_entry.expires_at = expires_at
            cache_entry.last_accessed_at = datetime.utcnow()
        else:
            # Create new
            cache_entry = InsightCache(
                content_hash=content_hash,
                insight_type=insight_type,
                cache_key=cache_key,
                result=result,
                expires_at=expires_at
            )
            db.add(cache_entry)
        
        db.commit()
    
    async def _call_openai(
        self,
        prompt: str,
        system_message: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        response_format: Optional[Dict] = None
    ) -> str:
        """
        Call OpenAI API with rate limiting
        
        Args:
            prompt: User prompt
            system_message: System instructions
            temperature: Sampling temperature (0-2)
            max_tokens: Max tokens in response
            response_format: Optional JSON schema
        
        Returns:
            Model response text
        """
        await self._check_rate_limit()
        
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": prompt}
        ]
        
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        if response_format:
            kwargs["response_format"] = response_format
        
        response = await self.client.chat.completions.create(**kwargs)
        
        return response.choices[0].message.content
    
    async def generate_summary(
        self,
        db: Session,
        content: str,
        length: str = "medium"
    ) -> Dict[str, str]:
        """
        Generate document summary
        
        Args:
            db: Database session
            content: Document content
            length: short/medium/long
        
        Returns:
            Dict with summary and key_points
        """
        content_hash = self._get_content_hash(content)
        cache_key = f"summary_{length}"
        
        # Check cache
        cached = await self._get_cached_result(db, content_hash, cache_key)
        if cached:
            return cached
        
        # Define length specifications
        length_specs = {
            "short": "1-2 sentences",
            "medium": "3-5 sentences", 
            "long": "a full paragraph (8-12 sentences)"
        }
        
        # Generate summary
        system_message = """You are an expert document summarizer. Create clear, concise summaries that capture the main points."""
        
        prompt = f"""Summarize the following document in {length_specs[length]}. Focus on key takeaways and main ideas.

Document:
{content[:5000]}  # Limit to first 5000 chars to save tokens

Provide:
1. Summary: {length_specs[length]}
2. Key Points: 3-5 bullet points of main ideas

Format as JSON:
{{"summary": "...", "key_points": ["...", "..."]}}"""
        
        response = await self._call_openai(
            prompt=prompt,
            system_message=system_message,
            temperature=0.5,
            max_tokens=500
        )
        
        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            # Fallback: parse manually
            result = {
                "summary": response.split("\n")[0],
                "key_points": []
            }
        
        # Cache result
        await self._set_cache_result(db, content_hash, cache_key, result)
        
        return result
    
    async def analyze_sentiment(
        self,
        db: Session,
        content: str
    ) -> Dict:
        """
        Analyze sentiment and tone
        
        Args:
            db: Database session
            content: Document content
        
        Returns:
            Dict with sentiment_score, label, confidence, tone, emotions
        """
        content_hash = self._get_content_hash(content)
        
        # Check cache
        cached = await self._get_cached_result(db, content_hash, "sentiment")
        if cached:
            return cached
        
        system_message = """You are an expert sentiment analyzer. Analyze text for sentiment, tone, and emotions with precision."""
        
        prompt = f"""Analyze the sentiment and tone of this document:

Document:
{content[:3000]}

Provide analysis in JSON format:
{{
    "sentiment_score": <float from -1 (very negative) to 1 (very positive)>,
    "sentiment_label": "<positive/neutral/negative>",
    "confidence": <float 0-1>,
    "tone": "<professional/casual/formal/persuasive/informative/emotional/etc>",
    "emotions": {{
        "joy": <0-1>,
        "anger": <0-1>,
        "sadness": <0-1>,
        "fear": <0-1>,
        "surprise": <0-1>
    }}
}}"""
        
        response = await self._call_openai(
            prompt=prompt,
            system_message=system_message,
            temperature=0.3,
            max_tokens=300
        )
        
        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            # Fallback neutral result
            result = {
                "sentiment_score": 0.0,
                "sentiment_label": "neutral",
                "confidence": 0.5,
                "tone": "informative",
                "emotions": {
                    "joy": 0.0,
                    "anger": 0.0,
                    "sadness": 0.0,
                    "fear": 0.0,
                    "surprise": 0.0
                }
            }
        
        # Cache result
        await self._set_cache_result(db, content_hash, "sentiment", result)
        
        return result
    
    async def extract_topics(
        self,
        db: Session,
        content: str,
        max_topics: int = 10
    ) -> Dict[str, List[str]]:
        """
        Extract topics and categories
        
        Args:
            db: Database session
            content: Document content
            max_topics: Maximum number of topics
        
        Returns:
            Dict with topics, categories, entities, keywords
        """
        content_hash = self._get_content_hash(content)
        
        # Check cache
        cached = await self._get_cached_result(db, content_hash, "topics")
        if cached:
            return cached
        
        system_message = """You are an expert at identifying topics, themes, and key concepts in documents."""
        
        prompt = f"""Extract topics and key information from this document:

Document:
{content[:4000]}

Identify:
1. Main topics (up to {max_topics})
2. Categories (business/technical/creative/etc)
3. Named entities (people, places, organizations)
4. Keywords (most important terms)

Format as JSON:
{{
    "topics": ["topic1", "topic2", ...],
    "categories": ["category1", "category2", ...],
    "entities": {{
        "people": ["name1", "name2"],
        "places": ["place1", "place2"],
        "organizations": ["org1", "org2"]
    }},
    "keywords": ["keyword1", "keyword2", ...]
}}"""
        
        response = await self._call_openai(
            prompt=prompt,
            system_message=system_message,
            temperature=0.4,
            max_tokens=500
        )
        
        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            # Fallback empty result
            result = {
                "topics": [],
                "categories": [],
                "entities": {"people": [], "places": [], "organizations": []},
                "keywords": []
            }
        
        # Cache result
        await self._set_cache_result(db, content_hash, "topics", result)
        
        return result
    
    async def get_suggestions(
        self,
        db: Session,
        content: str,
        focus: str = "all"
    ) -> List[Dict]:
        """
        Get writing suggestions
        
        Args:
            db: Database session
            content: Document content
            focus: grammar/style/readability/vocabulary/all
        
        Returns:
            List of suggestions
        """
        content_hash = self._get_content_hash(content)
        cache_key = f"suggestions_{focus}"
        
        # Check cache
        cached = await self._get_cached_result(db, content_hash, cache_key)
        if cached:
            return cached
        
        focus_instructions = {
            "grammar": "Focus on grammar, spelling, and punctuation errors.",
            "style": "Focus on writing style, clarity, and consistency.",
            "readability": "Focus on sentence complexity and readability improvements.",
            "vocabulary": "Focus on word choice and vocabulary enhancements.",
            "all": "Analyze all aspects: grammar, style, readability, and vocabulary."
        }
        
        system_message = f"""You are an expert writing coach. {focus_instructions[focus]} Provide specific, actionable suggestions."""
        
        prompt = f"""Analyze this text and provide suggestions:

Text:
{content[:2000]}

For each issue found, provide:
1. Type (grammar/style/readability/vocabulary)
2. Severity (error/warning/info)
3. Original text
4. Suggested replacement
5. Brief explanation

Format as JSON array:
[
    {{
        "type": "grammar",
        "severity": "error",
        "original": "...",
        "suggested": "...",
        "explanation": "...",
        "position": 0
    }}
]

Limit to top 10 most important suggestions."""
        
        response = await self._call_openai(
            prompt=prompt,
            system_message=system_message,
            temperature=0.3,
            max_tokens=1000
        )
        
        try:
            result = json.loads(response)
            if not isinstance(result, list):
                result = []
        except json.JSONDecodeError:
            result = []
        
        # Cache result
        await self._set_cache_result(db, content_hash, cache_key, result)
        
        return result
    
    async def assess_quality(
        self,
        db: Session,
        content: str
    ) -> Dict[str, float]:
        """
        Assess content quality
        
        Args:
            db: Database session
            content: Document content
        
        Returns:
            Dict with quality scores
        """
        content_hash = self._get_content_hash(content)
        
        # Check cache
        cached = await self._get_cached_result(db, content_hash, "quality")
        if cached:
            return cached
        
        system_message = """You are a content quality expert. Assess documents across multiple quality dimensions."""
        
        prompt = f"""Assess the quality of this document:

Document:
{content[:3000]}

Rate each dimension from 0-100:
1. Overall Quality: General content quality
2. Completeness: How complete and thorough
3. SEO: Search engine optimization potential
4. Engagement: Likely reader engagement

Format as JSON:
{{
    "overall_quality": <0-100>,
    "completeness": <0-100>,
    "seo_score": <0-100>,
    "engagement": <0-100>,
    "explanation": "Brief explanation of scores"
}}"""
        
        response = await self._call_openai(
            prompt=prompt,
            system_message=system_message,
            temperature=0.4,
            max_tokens=400
        )
        
        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            # Fallback neutral scores
            result = {
                "overall_quality": 50.0,
                "completeness": 50.0,
                "seo_score": 50.0,
                "engagement": 50.0,
                "explanation": "Unable to assess"
            }
        
        # Cache result
        await self._set_cache_result(db, content_hash, "quality", result)
        
        return result
    
    async def analyze_full_document(
        self,
        db: Session,
        content: str
    ) -> Dict:
        """
        Run full analysis: summary, sentiment, topics, suggestions, quality
        
        Args:
            db: Database session
            content: Document content
        
        Returns:
            Dict with all insights
        """
        # Run all analyses in parallel
        results = await asyncio.gather(
            self.generate_summary(db, content, "medium"),
            self.analyze_sentiment(db, content),
            self.extract_topics(db, content),
            self.get_suggestions(db, content, "all"),
            self.assess_quality(db, content),
            return_exceptions=True
        )
        
        # Unpack results
        summary_result = results[0] if not isinstance(results[0], Exception) else {}
        sentiment_result = results[1] if not isinstance(results[1], Exception) else {}
        topics_result = results[2] if not isinstance(results[2], Exception) else {}
        suggestions_result = results[3] if not isinstance(results[3], Exception) else []
        quality_result = results[4] if not isinstance(results[4], Exception) else {}
        
        return {
            "summary": summary_result,
            "sentiment": sentiment_result,
            "topics": topics_result,
            "suggestions": suggestions_result,
            "quality": quality_result
        }


# Singleton instance
_ai_service_instance: Optional[AIService] = None


def get_ai_service() -> AIService:
    """Get or create AI service singleton"""
    global _ai_service_instance
    
    if _ai_service_instance is None:
        _ai_service_instance = AIService()
    
    return _ai_service_instance
