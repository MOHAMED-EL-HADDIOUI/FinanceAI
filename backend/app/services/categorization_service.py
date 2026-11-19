"""
Auto-categorization service using embeddings and ML-based classification.
"""

from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.document import Document
from app.ai.embeddings import get_embedding_function


class CategorizationService:
    """
    Intelligent document categorization using semantic similarity and rule-based logic.
    
    Features:
    - Embedding-based similarity search
    - Multi-label classification
    - Confidence scoring
    - Category suggestions
    - Learning from user corrections
    """
    
    # Predefined categories with keywords and patterns
    CATEGORY_PROFILES = {
        "invoice": {
            "keywords": ["invoice", "bill", "payment due", "total amount", "tax", "subtotal", "invoice number", "due date"],
            "patterns": ["invoice #", "inv-", "bill to:", "amount due"],
            "confidence_boost": 0.15,
        },
        "receipt": {
            "keywords": ["receipt", "purchased", "transaction", "card number", "merchant", "thank you for your purchase"],
            "patterns": ["receipt #", "txn", "payment received", "pos"],
            "confidence_boost": 0.12,
        },
        "contract": {
            "keywords": ["agreement", "contract", "terms and conditions", "party", "whereas", "parties agree", "effective date"],
            "patterns": ["contract #", "agreement between", "this contract", "signatory"],
            "confidence_boost": 0.15,
        },
        "statement": {
            "keywords": ["statement", "account", "balance", "transaction history", "opening balance", "closing balance"],
            "patterns": ["statement period", "account number", "statement date"],
            "confidence_boost": 0.10,
        },
        "report": {
            "keywords": ["report", "analysis", "findings", "summary", "conclusion", "executive summary", "recommendations"],
            "patterns": ["quarterly report", "annual report", "financial report"],
            "confidence_boost": 0.08,
        },
        "letter": {
            "keywords": ["dear", "sincerely", "regards", "correspondence", "to whom it may concern"],
            "patterns": ["dear sir/madam", "yours sincerely", "best regards"],
            "confidence_boost": 0.10,
        },
        "form": {
            "keywords": ["application", "form", "questionnaire", "please fill", "applicant", "signature required"],
            "patterns": ["form #", "application for", "please complete"],
            "confidence_boost": 0.12,
        },
        "legal": {
            "keywords": ["legal", "court", "plaintiff", "defendant", "judgment", "attorney", "law", "statute"],
            "patterns": ["case no.", "in the matter of", "hereby certify"],
            "confidence_boost": 0.18,
        },
        "financial": {
            "keywords": ["financial", "revenue", "expense", "profit", "loss", "assets", "liabilities", "cash flow"],
            "patterns": ["p&l", "balance sheet", "income statement"],
            "confidence_boost": 0.12,
        },
        "memo": {
            "keywords": ["memo", "memorandum", "from:", "to:", "subject:", "re:", "internal"],
            "patterns": ["memorandum to", "memo from", "internal memo"],
            "confidence_boost": 0.10,
        },
        "policy": {
            "keywords": ["policy", "procedure", "guideline", "protocol", "rules", "regulations"],
            "patterns": ["policy number", "effective date", "revision"],
            "confidence_boost": 0.12,
        },
        "certificate": {
            "keywords": ["certificate", "certification", "certify", "awarded to", "completion", "achievement"],
            "patterns": ["certificate of", "hereby certifies", "certified that"],
            "confidence_boost": 0.15,
        },
        "proposal": {
            "keywords": ["proposal", "project scope", "deliverables", "timeline", "budget", "objectives"],
            "patterns": ["proposal for", "project proposal", "submitted by"],
            "confidence_boost": 0.10,
        },
    }
    
    def __init__(self, db: Session):
        self.db = db
        self.embedding_fn = get_embedding_function()
    
    def categorize_document(
        self,
        document_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Categorize a document using multiple strategies.
        
        Args:
            document_id: Document UUID
            content: Full document text content
            metadata: Optional metadata (filename, file_type, etc.)
        
        Returns:
            {
                "category": str,
                "confidence": float,
                "suggested_categories": List[Dict],
                "reasoning": str
            }
        """
        # Prepare content for analysis
        content_lower = content.lower()
        filename = metadata.get("filename", "").lower() if metadata else ""
        
        # Strategy 1: Rule-based keyword matching
        keyword_scores = self._score_by_keywords(content_lower, filename)
        
        # Strategy 2: Embedding-based similarity with existing categorized docs
        embedding_scores = self._score_by_embeddings(content, document_id)
        
        # Strategy 3: Pattern matching
        pattern_scores = self._score_by_patterns(content_lower)
        
        # Combine scores with weighted average
        combined_scores = {}
        for category in self.CATEGORY_PROFILES.keys():
            keyword_score = keyword_scores.get(category, 0.0)
            embedding_score = embedding_scores.get(category, 0.0)
            pattern_score = pattern_scores.get(category, 0.0)
            
            # Weighted combination: embeddings 50%, keywords 30%, patterns 20%
            combined_scores[category] = (
                0.50 * embedding_score +
                0.30 * keyword_score +
                0.20 * pattern_score
            )
        
        # Sort by score
        sorted_categories = sorted(
            combined_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # Top category
        top_category, top_score = sorted_categories[0] if sorted_categories else ("uncategorized", 0.0)
        
        # Suggested categories (top 3)
        suggested_categories = [
            {
                "category": cat,
                "confidence": round(score, 3),
                "match_reasons": self._get_match_reasons(cat, content_lower, filename)
            }
            for cat, score in sorted_categories[:3]
            if score > 0.20  # Minimum threshold
        ]
        
        # Generate reasoning
        reasoning = self._generate_reasoning(
            top_category,
            top_score,
            keyword_scores.get(top_category, 0),
            embedding_scores.get(top_category, 0),
            pattern_scores.get(top_category, 0)
        )
        
        return {
            "category": top_category,
            "confidence": round(top_score, 3),
            "suggested_categories": suggested_categories,
            "reasoning": reasoning,
        }
    
    def _score_by_keywords(self, content: str, filename: str) -> Dict[str, float]:
        """Score categories based on keyword presence."""
        scores = {}
        
        for category, profile in self.CATEGORY_PROFILES.items():
            keywords = profile["keywords"]
            
            # Count keyword matches
            content_matches = sum(1 for kw in keywords if kw in content)
            filename_matches = sum(1 for kw in keywords if kw in filename)
            
            # Normalize score
            total_keywords = len(keywords)
            content_score = content_matches / total_keywords if total_keywords > 0 else 0
            filename_score = filename_matches / total_keywords if total_keywords > 0 else 0
            
            # Combined score (content 80%, filename 20%)
            score = 0.80 * content_score + 0.20 * filename_score
            
            # Apply confidence boost
            score = min(1.0, score + profile.get("confidence_boost", 0))
            
            scores[category] = score
        
        return scores
    
    def _score_by_patterns(self, content: str) -> Dict[str, float]:
        """Score categories based on pattern matching."""
        scores = {}
        
        for category, profile in self.CATEGORY_PROFILES.items():
            patterns = profile.get("patterns", [])
            
            # Count pattern matches
            matches = sum(1 for pattern in patterns if pattern in content)
            
            # Normalize score
            score = matches / len(patterns) if patterns else 0
            scores[category] = min(1.0, score)
        
        return scores
    
    def _score_by_embeddings(self, content: str, document_id: str) -> Dict[str, float]:
        """Score categories based on similarity to existing categorized documents."""
        scores = {}
        
        try:
            # Get embedding for current document
            query_embedding = self.embedding_fn(content)
            
            # Get sample documents for each category (max 10 per category)
            for category in self.CATEGORY_PROFILES.keys():
                similar_docs = self.db.query(Document).filter(
                    Document.category == category,
                    Document.id != document_id,
                    Document.embedding.isnot(None)
                ).limit(10).all()
                
                if not similar_docs:
                    scores[category] = 0.0
                    continue
                
                # Calculate average cosine similarity
                similarities = []
                for doc in similar_docs:
                    if doc.embedding:
                        # Assuming embedding is stored as array
                        similarity = self._cosine_similarity(
                            query_embedding,
                            doc.embedding
                        )
                        similarities.append(similarity)
                
                # Average similarity as score
                scores[category] = np.mean(similarities) if similarities else 0.0
        
        except Exception as e:
            print(f"Embedding scoring error: {e}")
            # Fallback: return zero scores
            scores = {cat: 0.0 for cat in self.CATEGORY_PROFILES.keys()}
        
        return scores
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        vec1_np = np.array(vec1)
        vec2_np = np.array(vec2)
        
        dot_product = np.dot(vec1_np, vec2_np)
        norm1 = np.linalg.norm(vec1_np)
        norm2 = np.linalg.norm(vec2_np)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _get_match_reasons(self, category: str, content: str, filename: str) -> List[str]:
        """Get reasons why a category matched."""
        reasons = []
        profile = self.CATEGORY_PROFILES.get(category, {})
        
        # Check keywords
        matched_keywords = [kw for kw in profile.get("keywords", []) if kw in content or kw in filename]
        if matched_keywords:
            reasons.append(f"Keywords: {', '.join(matched_keywords[:3])}")
        
        # Check patterns
        matched_patterns = [p for p in profile.get("patterns", []) if p in content]
        if matched_patterns:
            reasons.append(f"Patterns: {', '.join(matched_patterns[:2])}")
        
        return reasons
    
    def _generate_reasoning(
        self,
        category: str,
        combined_score: float,
        keyword_score: float,
        embedding_score: float,
        pattern_score: float
    ) -> str:
        """Generate human-readable reasoning for the classification."""
        if combined_score < 0.30:
            return f"Low confidence classification. Document may be '{category}' but requires manual review."
        
        reasons = []
        if keyword_score > 0.40:
            reasons.append("strong keyword matches")
        if embedding_score > 0.60:
            reasons.append("high similarity to existing documents")
        if pattern_score > 0.50:
            reasons.append("common structural patterns")
        
        if reasons:
            return f"Classified as '{category}' based on {', '.join(reasons)}."
        else:
            return f"Classified as '{category}' with moderate confidence."
    
    def get_category_suggestions(
        self,
        content: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Get top K category suggestions for a document.
        
        Args:
            content: Document text content
            top_k: Number of suggestions to return
        
        Returns:
            List of {category, confidence, reasons}
        """
        content_lower = content.lower()
        
        keyword_scores = self._score_by_keywords(content_lower, "")
        pattern_scores = self._score_by_patterns(content_lower)
        
        # Combine scores (since no embedding yet)
        combined_scores = {}
        for category in self.CATEGORY_PROFILES.keys():
            combined_scores[category] = (
                0.60 * keyword_scores.get(category, 0.0) +
                0.40 * pattern_scores.get(category, 0.0)
            )
        
        # Sort and return top K
        sorted_categories = sorted(
            combined_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]
        
        return [
            {
                "category": cat,
                "confidence": round(score, 3),
                "reasons": self._get_match_reasons(cat, content_lower, "")
            }
            for cat, score in sorted_categories
            if score > 0.15
        ]
    
    def learn_from_correction(
        self,
        document_id: str,
        predicted_category: str,
        actual_category: str,
        content: str
    ) -> None:
        """
        Learn from user corrections to improve future predictions.
        
        This could be extended to:
        - Update category profiles with new keywords
        - Adjust confidence boosts
        - Store corrections for model retraining
        
        For now, we just log the correction.
        """
        # TODO: Implement learning logic
        # - Store corrections in a separate table
        # - Periodically retrain or adjust weights
        # - Update CATEGORY_PROFILES dynamically
        
        print(f"[LEARNING] Document {document_id}: {predicted_category} -> {actual_category}")
    
    def get_category_stats(self) -> Dict[str, Any]:
        """Get statistics about categorized documents."""
        stats = {}
        
        for category in self.CATEGORY_PROFILES.keys():
            count = self.db.query(func.count(Document.id)).filter(
                Document.category == category
            ).scalar()
            
            stats[category] = {
                "count": count,
                "percentage": 0.0  # Will calculate after getting total
            }
        
        # Uncategorized
        uncategorized_count = self.db.query(func.count(Document.id)).filter(
            Document.category.is_(None) | (Document.category == "uncategorized")
        ).scalar()
        
        stats["uncategorized"] = {
            "count": uncategorized_count,
            "percentage": 0.0
        }
        
        # Calculate percentages
        total = sum(s["count"] for s in stats.values())
        if total > 0:
            for category in stats:
                stats[category]["percentage"] = round(
                    (stats[category]["count"] / total) * 100, 2
                )
        
        return {
            "total_documents": total,
            "categories": stats,
            "timestamp": datetime.utcnow().isoformat()
        }
