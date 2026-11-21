"""Dynamic question suggestions based on user history and trending topics."""
from sqlalchemy.orm import Session
from app.models import Message

# Static fallback suggestions
STATIC_SUGGESTIONS = {
    "fr": [
        "Quelles sont les étapes de l'exécution budgétaire ?",
        "Comment fonctionne la Trésorerie Générale du Royaume ?",
        "Quels sont les seuils des marchés publics au Maroc ?",
        "Quelle est la procédure d'engagement des dépenses publiques ?",
        "Comment sont contrôlées les dépenses publiques ?",
        "Qu'est-ce que le contrôle de l'engagement ?",
        "Qui est responsable de l'ordonnancement des paiements ?",
        "Comment fonctionne le système de la comptabilité publique ?",
        "Quelles sont les missions de la Cour des Comptes ?",
        "Comment est structuré le budget de l'État marocain ?",
    ],
    "ar": [
        "ما هي مراحل تنفيذ الميزانية؟",
        "كيف تعمل الخزينة العامة للمملكة؟",
        "ما هي عتبات الصفقات العمومية في المغرب؟",
        "ما هي إجراءات الالتزام بالنفقات العمومية؟",
        "كيف يتم مراقبة النفقات العمومية؟",
        "ما هو التدبير الميزانياتي؟",
        "من المسؤول عن الأمر بالصرف؟",
        "كيف يعمل نظام المحاسبة العمومية؟",
    ],
    "en": [
        "What are the budget execution steps?",
        "How does the General Treasury of the Kingdom work?",
        "What are the public procurement thresholds in Morocco?",
        "What is the public expenditure commitment procedure?",
        "How are public expenditures controlled?",
        "What is expenditure commitment control?",
        "Who is responsible for payment authorization?",
        "How does the public accounting system work?",
    ],
    "es": [
        "¿Cuáles son los pasos de ejecución presupuestaria?",
        "¿Cómo funciona la Tesorería General del Reino?",
        "¿Cuáles son los umbrales de contratación pública en Marruecos?",
        "¿Cuál es el procedimiento de compromiso de gasto público?",
        "¿Cómo se controlan los gastos públicos?",
        "¿Qué es el control de compromiso de gastos?",
    ],
}


def get_suggestions(
    db: Session,
    language: str = "fr",
    limit: int = 5,
    user_id: str | None = None,
    tenant_id: str = "default",
) -> list[str]:
    """
    Get question suggestions for the user.

    Tries to provide personalized suggestions based on:
    1. User's recent query history
    2. Trending topics within the same tenant
    3. Static fallback suggestions
    """
    suggestions = []

    # Try to get personalized suggestions if user_id provided
    if user_id:
        personalized = _get_personalized_suggestions(db, user_id, language, limit, tenant_id=tenant_id)
        suggestions.extend(personalized)

    # If we need more, add trending topics (strictly scoped to tenant_id)
    if len(suggestions) < limit:
        trending = _get_trending_suggestions(db, language, limit - len(suggestions), tenant_id=tenant_id)
        suggestions.extend(trending)

    # Fill remaining with static suggestions
    if len(suggestions) < limit:
        static = STATIC_SUGGESTIONS.get(language, STATIC_SUGGESTIONS["fr"])
        # Shuffle to provide variety
        import random
        shuffled = random.sample(static, min(len(static), limit - len(suggestions)))
        suggestions.extend(shuffled)

    return suggestions[:limit]


def _get_personalized_suggestions(
    db: Session,
    user_id: str,
    language: str,
    limit: int,
    tenant_id: str = "default",
) -> list[str]:
    """Get suggestions based on user's query history."""
    # Get user's conversations within their tenant
    from app.models import Conversation

    user_conversations = db.query(Conversation.id).filter(
        Conversation.user_id == user_id,
        Conversation.tenant_id == tenant_id,
    ).all()

    if not user_conversations:
        return []

    conversation_ids = [c[0] for c in user_conversations]

    # Get recent user messages
    recent_messages = db.query(Message.content).filter(
        Message.conversation_id.in_(conversation_ids),
        Message.role == "user",
        Message.language == language
    ).order_by(Message.created_at.desc()).limit(20).all()

    if not recent_messages:
        return []

    # Extract keywords from user's questions
    keywords = set()
    for (content,) in recent_messages:
        words = content.lower().split()
        for word in words:
            if len(word) > 5:  # Only meaningful words
                keywords.add(word)

    # Find related questions from static pool
    static = STATIC_SUGGESTIONS.get(language, STATIC_SUGGESTIONS["fr"])
    related = []

    for question in static:
        question_lower = question.lower()
        # Check if question contains any of user's keywords
        if any(keyword in question_lower for keyword in keywords):
            related.append(question)

    return related[:limit]


def _get_trending_suggestions(
    db: Session,
    language: str,
    limit: int,
    tenant_id: str = "default",
) -> list[str]:
    """Get suggestions based on trending topics within the tenant."""
    from datetime import datetime, timedelta
    from app.models import Conversation

    # Get recent popular queries (last 7 days) scoped strictly by tenant
    cutoff = datetime.utcnow() - timedelta(days=7)

    # Get message contents
    messages = (
        db.query(Message.content)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(
            Conversation.tenant_id == tenant_id,
            Message.role == "user",
            Message.language == language,
            Message.created_at >= cutoff,
        )
        .all()
    )

    if not messages:
        return []

    # Count question frequency
    question_freq: dict[str, int] = {}
    for (content,) in messages:
        # Normalize question
        normalized = content.strip().lower()
        if len(normalized) > 10:  # Filter out very short queries
            question_freq[content] = question_freq.get(content, 0) + 1

    # Sort by frequency
    sorted_questions = sorted(
        question_freq.items(),
        key=lambda x: x[1],
        reverse=True
    )

    # Return top trending questions
    return [q for q, _ in sorted_questions[:limit]]


def get_related_questions(
    db: Session,
    question: str,
    language: str = "fr",
    limit: int = 3
) -> list[str]:
    """
    Get questions related to the current question.

    Useful for "People also asked" feature.
    """
    # Simple keyword-based matching
    keywords = {word.lower() for word in question.split() if len(word) > 4}

    if not keywords:
        return []

    # Get static suggestions
    static = STATIC_SUGGESTIONS.get(language, STATIC_SUGGESTIONS["fr"])

    # Score each suggestion based on keyword overlap
    scores = []
    for suggestion in static:
        if suggestion.lower() == question.lower():
            continue  # Skip same question

        suggestion_words = {word.lower() for word in suggestion.split()}
        overlap = len(keywords & suggestion_words)

        if overlap > 0:
            scores.append((suggestion, overlap))

    # Sort by overlap score
    scores.sort(key=lambda x: x[1], reverse=True)

    return [q for q, _ in scores[:limit]]
