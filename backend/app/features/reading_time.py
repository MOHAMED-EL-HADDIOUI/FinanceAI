"""Calculate estimated reading time for documents."""
from typing import Optional

# Average reading speeds (words per minute) by language
READING_SPEEDS = {
    'fr': 200,   # French
    'ar': 180,   # Arabic (slightly slower due to script complexity)
    'en': 230,   # English (fastest)
    'es': 210,   # Spanish
}


def estimate_reading_time(
    text: str,
    language: str = 'fr',
    include_seconds: bool = False
) -> int:
    """
    Estimate reading time for a text.
    
    Args:
        text: The text to estimate reading time for
        language: Language code (fr, ar, en, es)
        include_seconds: If True, returns time in seconds instead of minutes
    
    Returns:
        Estimated reading time in minutes (or seconds if include_seconds=True)
    """
    if not text or not text.strip():
        return 0
    
    # Count words
    words = len(text.split())
    
    # Get reading speed for language
    wpm = READING_SPEEDS.get(language, 200)
    
    # Calculate time
    if include_seconds:
        # Return in seconds
        return max(30, int((words / wpm) * 60))  # Minimum 30 seconds
    else:
        # Return in minutes
        minutes = words / wpm
        return max(1, int(round(minutes)))  # Minimum 1 minute


def format_reading_time(minutes: int, language: str = 'fr') -> str:
    """
    Format reading time as human-readable string.
    
    Args:
        minutes: Reading time in minutes
        language: Language for formatting
    
    Returns:
        Formatted string like "5 min read"
    """
    if minutes == 0:
        return ""
    
    if language == 'fr':
        if minutes == 1:
            return "1 min de lecture"
        else:
            return f"{minutes} min de lecture"
    elif language == 'ar':
        if minutes == 1:
            return "دقيقة واحدة للقراءة"
        else:
            return f"{minutes} دقيقة للقراءة"
    elif language == 'en':
        if minutes == 1:
            return "1 min read"
        else:
            return f"{minutes} min read"
    elif language == 'es':
        if minutes == 1:
            return "1 min de lectura"
        else:
            return f"{minutes} min de lectura"
    else:
        return f"{minutes} min"


def add_reading_time_to_document(document: dict) -> dict:
    """
    Add reading_time and reading_time_formatted fields to a document dict.
    
    Args:
        document: Document dictionary with 'content' and 'language' fields
    
    Returns:
        Document dictionary with added reading time fields
    """
    content = document.get('content', '')
    language = document.get('language', 'fr')
    
    minutes = estimate_reading_time(content, language)
    
    document['reading_time'] = minutes
    document['reading_time_formatted'] = format_reading_time(minutes, language)
    
    return document


def categorize_reading_time(minutes: int) -> str:
    """
    Categorize reading time into buckets.
    
    Useful for filtering or grouping documents.
    
    Args:
        minutes: Reading time in minutes
    
    Returns:
        Category string: 'quick', 'short', 'medium', 'long'
    """
    if minutes <= 2:
        return 'quick'    # < 2 min
    elif minutes <= 5:
        return 'short'    # 2-5 min
    elif minutes <= 15:
        return 'medium'   # 5-15 min
    else:
        return 'long'     # 15+ min
