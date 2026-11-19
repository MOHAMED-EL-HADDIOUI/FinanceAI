"""
NLP Service

Local NLP processing using spaCy and NLTK:
- Readability calculations (Flesch-Kincaid, Gunning Fog)
- Entity recognition (names, places, organizations)
- Language detection
- Keyword extraction
- Statistical analysis

No API costs, fast processing, privacy-friendly
"""

import re
from typing import Dict, List, Tuple, Optional
from collections import Counter
import math

try:
    import spacy
    from spacy.lang.en import English
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False

try:
    import textstat
    TEXTSTAT_AVAILABLE = True
except ImportError:
    TEXTSTAT_AVAILABLE = False

try:
    from langdetect import detect, LangDetectException
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False


class NLPService:
    """
    Local NLP processing service
    
    Provides fast, offline text analysis without API calls
    """
    
    def __init__(self):
        """Initialize NLP service with spaCy model"""
        self.nlp = None
        
        if SPACY_AVAILABLE:
            try:
                # Try to load English model
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                # Model not installed, use blank English
                self.nlp = English()
    
    def calculate_readability(self, content: str) -> Dict[str, float]:
        """
        Calculate readability metrics
        
        Args:
            content: Document content
        
        Returns:
            Dict with readability scores
        """
        if not content:
            return {
                "flesch_reading_ease": 0.0,
                "flesch_kincaid_grade": 0.0,
                "gunning_fog": 0.0,
                "smog_index": 0.0,
                "coleman_liau_index": 0.0,
                "automated_readability_index": 0.0,
                "dale_chall_readability_score": 0.0,
                "difficult_words": 0,
                "linsear_write_formula": 0.0,
                "text_standard": "Unknown"
            }
        
        if not TEXTSTAT_AVAILABLE:
            # Fallback: simple word/sentence count
            words = len(content.split())
            sentences = len(re.split(r'[.!?]+', content))
            avg_words_per_sentence = words / max(sentences, 1)
            
            return {
                "flesch_reading_ease": 0.0,
                "flesch_kincaid_grade": avg_words_per_sentence,
                "gunning_fog": 0.0,
                "smog_index": 0.0,
                "coleman_liau_index": 0.0,
                "automated_readability_index": 0.0,
                "dale_chall_readability_score": 0.0,
                "difficult_words": 0,
                "linsear_write_formula": 0.0,
                "text_standard": f"Grade {int(avg_words_per_sentence)}"
            }
        
        return {
            "flesch_reading_ease": textstat.flesch_reading_ease(content),
            "flesch_kincaid_grade": textstat.flesch_kincaid_grade(content),
            "gunning_fog": textstat.gunning_fog(content),
            "smog_index": textstat.smog_index(content),
            "coleman_liau_index": textstat.coleman_liau_index(content),
            "automated_readability_index": textstat.automated_readability_index(content),
            "dale_chall_readability_score": textstat.dale_chall_readability_score(content),
            "difficult_words": textstat.difficult_words(content),
            "linsear_write_formula": textstat.linsear_write_formula(content),
            "text_standard": textstat.text_standard(content, float_output=False)
        }
    
    def extract_entities(self, content: str) -> Dict[str, List[str]]:
        """
        Extract named entities using spaCy
        
        Args:
            content: Document content
        
        Returns:
            Dict with entity types and lists
        """
        if not self.nlp or not content:
            return {
                "people": [],
                "places": [],
                "organizations": [],
                "dates": [],
                "money": [],
                "other": []
            }
        
        # Limit content to avoid performance issues
        doc = self.nlp(content[:10000])
        
        entities = {
            "people": [],
            "places": [],
            "organizations": [],
            "dates": [],
            "money": [],
            "other": []
        }
        
        for ent in doc.ents:
            entity_text = ent.text.strip()
            
            if ent.label_ == "PERSON":
                entities["people"].append(entity_text)
            elif ent.label_ in ["GPE", "LOC"]:
                entities["places"].append(entity_text)
            elif ent.label_ == "ORG":
                entities["organizations"].append(entity_text)
            elif ent.label_ == "DATE":
                entities["dates"].append(entity_text)
            elif ent.label_ == "MONEY":
                entities["money"].append(entity_text)
            else:
                entities["other"].append(entity_text)
        
        # Remove duplicates while preserving order
        for key in entities:
            seen = set()
            entities[key] = [x for x in entities[key] if not (x in seen or seen.add(x))]
        
        return entities
    
    def detect_language(self, content: str) -> str:
        """
        Detect document language
        
        Args:
            content: Document content
        
        Returns:
            Language code (en, es, fr, de, etc)
        """
        if not content or not LANGDETECT_AVAILABLE:
            return "en"  # Default to English
        
        try:
            # Use first 1000 chars for detection
            lang = detect(content[:1000])
            return lang
        except LangDetectException:
            return "en"
    
    def analyze_complexity(self, content: str) -> Dict[str, float]:
        """
        Analyze text complexity
        
        Args:
            content: Document content
        
        Returns:
            Dict with complexity metrics
        """
        if not content:
            return {
                "avg_word_length": 0.0,
                "avg_sentence_length": 0.0,
                "lexical_diversity": 0.0,
                "sentence_length_variance": 0.0,
                "complexity_score": 0.0
            }
        
        # Basic text statistics
        words = content.split()
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # Calculate metrics
        word_count = len(words)
        sentence_count = len(sentences)
        
        if word_count == 0 or sentence_count == 0:
            return {
                "avg_word_length": 0.0,
                "avg_sentence_length": 0.0,
                "lexical_diversity": 0.0,
                "sentence_length_variance": 0.0,
                "complexity_score": 0.0
            }
        
        # Average word length
        avg_word_length = sum(len(word) for word in words) / word_count
        
        # Average sentence length
        avg_sentence_length = word_count / sentence_count
        
        # Lexical diversity (unique words / total words)
        unique_words = len(set(word.lower() for word in words))
        lexical_diversity = unique_words / word_count
        
        # Sentence length variance
        sentence_lengths = [len(s.split()) for s in sentences]
        mean_length = sum(sentence_lengths) / len(sentence_lengths)
        variance = sum((x - mean_length) ** 2 for x in sentence_lengths) / len(sentence_lengths)
        
        # Overall complexity score (0-100)
        # Higher = more complex
        complexity_score = min(100, (
            (avg_word_length * 5) +
            (avg_sentence_length * 2) +
            (variance * 0.5) +
            ((1 - lexical_diversity) * 20)
        ))
        
        return {
            "avg_word_length": round(avg_word_length, 2),
            "avg_sentence_length": round(avg_sentence_length, 2),
            "lexical_diversity": round(lexical_diversity, 3),
            "sentence_length_variance": round(variance, 2),
            "complexity_score": round(complexity_score, 2)
        }
    
    def extract_keywords(
        self,
        content: str,
        top_n: int = 10,
        min_length: int = 3
    ) -> List[Tuple[str, int]]:
        """
        Extract top keywords by frequency
        
        Args:
            content: Document content
            top_n: Number of top keywords to return
            min_length: Minimum word length
        
        Returns:
            List of (keyword, frequency) tuples
        """
        if not content:
            return []
        
        # Common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
            'what', 'which', 'who', 'when', 'where', 'why', 'how', 'all', 'each',
            'every', 'both', 'few', 'more', 'most', 'other', 'some', 'such', 'no',
            'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very'
        }
        
        # Extract words
        words = re.findall(r'\b[a-zA-Z]+\b', content.lower())
        
        # Filter words
        filtered_words = [
            word for word in words
            if len(word) >= min_length and word not in stop_words
        ]
        
        # Count frequencies
        word_counts = Counter(filtered_words)
        
        # Return top N
        return word_counts.most_common(top_n)
    
    def calculate_statistics(self, content: str) -> Dict[str, int]:
        """
        Calculate basic text statistics
        
        Args:
            content: Document content
        
        Returns:
            Dict with statistics
        """
        if not content:
            return {
                "word_count": 0,
                "character_count": 0,
                "character_count_no_spaces": 0,
                "sentence_count": 0,
                "paragraph_count": 0,
                "line_count": 0,
                "reading_time_minutes": 0
            }
        
        # Word count
        words = content.split()
        word_count = len(words)
        
        # Character counts
        character_count = len(content)
        character_count_no_spaces = len(content.replace(" ", ""))
        
        # Sentence count
        sentences = re.split(r'[.!?]+', content)
        sentence_count = len([s for s in sentences if s.strip()])
        
        # Paragraph count
        paragraphs = content.split('\n\n')
        paragraph_count = len([p for p in paragraphs if p.strip()])
        
        # Line count
        lines = content.split('\n')
        line_count = len(lines)
        
        # Reading time (average 200 words per minute)
        reading_time_minutes = max(1, round(word_count / 200))
        
        return {
            "word_count": word_count,
            "character_count": character_count,
            "character_count_no_spaces": character_count_no_spaces,
            "sentence_count": sentence_count,
            "paragraph_count": paragraph_count,
            "line_count": line_count,
            "reading_time_minutes": reading_time_minutes
        }
    
    def analyze_full_text(self, content: str) -> Dict:
        """
        Run complete local NLP analysis
        
        Args:
            content: Document content
        
        Returns:
            Dict with all NLP insights
        """
        return {
            "readability": self.calculate_readability(content),
            "entities": self.extract_entities(content),
            "language": self.detect_language(content),
            "complexity": self.analyze_complexity(content),
            "keywords": dict(self.extract_keywords(content)),
            "statistics": self.calculate_statistics(content)
        }


# Singleton instance
_nlp_service_instance: Optional[NLPService] = None


def get_nlp_service() -> NLPService:
    """Get or create NLP service singleton"""
    global _nlp_service_instance
    
    if _nlp_service_instance is None:
        _nlp_service_instance = NLPService()
    
    return _nlp_service_instance
