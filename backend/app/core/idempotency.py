"""
Idempotency Key Handler
Phase 1 - Production Blockers

Prevents duplicate mutations by storing and checking idempotency keys.
"""
import logging
from datetime import datetime
from typing import Optional, Callable, Any
from functools import wraps

from fastapi import Header, Request, Response
from sqlalchemy.orm import Session

from app.models.idempotency import IdempotencyKey

logger = logging.getLogger(__name__)


# Endpoints that support idempotency keys
IDEMPOTENT_ENDPOINTS = {
    "/api/v1/documents": ["POST"],
    "/api/v1/documents/batch": ["POST"],
    "/api/v1/auth/register": ["POST"],
    "/api/v1/teams": ["POST"],
    "/api/v1/comments": ["POST"],
}


def is_idempotent_endpoint(path: str, method: str) -> bool:
    """Check if endpoint supports idempotency"""
    if path in IDEMPOTENT_ENDPOINTS:
        return method in IDEMPOTENT_ENDPOINTS[path]
    return False


def get_cached_response(
    db: Session,
    idempotency_key: str,
    path: str,
    method: str
) -> Optional[dict]:
    """
    Check if idempotency key exists and return cached response
    
    Returns:
        Cached response dict if key exists and not expired
        None if key doesn't exist or expired
    """
    key_record = db.query(IdempotencyKey).filter(
        IdempotencyKey.key == idempotency_key
    ).first()
    
    if not key_record:
        return None
    
    # Check if expired
    if key_record.is_expired():
        logger.info(f"Idempotency key expired: {idempotency_key}")
        # Delete expired key
        db.delete(key_record)
        db.commit()
        return None
    
    # Verify path and method match (prevent key reuse across endpoints)
    if key_record.request_path != path or key_record.request_method != method:
        logger.warning(
            f"Idempotency key path/method mismatch: {idempotency_key} "
            f"(expected {path} {method}, got {key_record.request_path} {key_record.request_method})"
        )
        return None
    
    logger.info(f"Idempotency key hit: {idempotency_key}")
    return key_record.response_body


def store_idempotent_response(
    db: Session,
    idempotency_key: str,
    response: dict,
    path: str,
    method: str,
    user_id: Optional[str] = None,
    ttl_hours: int = 24
) -> None:
    """
    Store response for idempotency key
    
    Args:
        db: Database session
        idempotency_key: Unique idempotency key
        response: Response body to cache
        path: Request path
        method: HTTP method
        user_id: User ID (optional)
        ttl_hours: Time to live in hours (default 24)
    """
    try:
        key_record = IdempotencyKey.create(
            key=idempotency_key,
            response=response,
            path=path,
            method=method,
            user_id=user_id,
            ttl_hours=ttl_hours
        )
        db.add(key_record)
        db.commit()
        logger.info(f"Stored idempotency key: {idempotency_key}")
    except Exception as e:
        logger.error(f"Failed to store idempotency key: {e}")
        db.rollback()
        # Don't fail the request if we can't store the key


def with_idempotency(
    db_getter: Callable[[], Session],
    ttl_hours: int = 24
):
    """
    Decorator to add idempotency support to an endpoint
    
    Usage:
        @router.post("/api/v1/documents")
        @with_idempotency(db_getter=lambda: get_db())
        async def upload_document(
            file: UploadFile,
            idempotency_key: str = Header(None, alias="Idempotency-Key"),
            db: Session = Depends(get_db)
        ):
            ...
    
    Args:
        db_getter: Function that returns database session
        ttl_hours: How long to cache responses (default 24h)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Extract idempotency key from kwargs
            idempotency_key = kwargs.get("idempotency_key")
            db = kwargs.get("db")
            
            if not db:
                # Try to get db from db_getter
                db = db_getter()
            
            # If no idempotency key provided, execute normally
            if not idempotency_key:
                return await func(*args, **kwargs)
            
            # Get request context (path and method)
            request: Optional[Request] = kwargs.get("request")
            path = request.url.path if request else "unknown"
            method = request.method if request else "POST"
            
            # Check for cached response
            cached = get_cached_response(db, idempotency_key, path, method)
            if cached:
                logger.info(f"Returning cached response for idempotency key: {idempotency_key}")
                return cached
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Store result for future requests
            user = kwargs.get("u") or kwargs.get("current_user")
            user_id = str(user.id) if user and hasattr(user, "id") else None
            
            store_idempotent_response(
                db=db,
                idempotency_key=idempotency_key,
                response=result if isinstance(result, dict) else {"data": result},
                path=path,
                method=method,
                user_id=user_id,
                ttl_hours=ttl_hours
            )
            
            return result
        
        return wrapper
    
    return decorator


def cleanup_expired_keys(db: Session) -> int:
    """
    Clean up expired idempotency keys
    Should be run periodically (e.g., daily via Celery Beat)
    
    Returns:
        Number of keys deleted
    """
    now = datetime.utcnow()
    count = db.query(IdempotencyKey).filter(
        IdempotencyKey.expires_at < now
    ).delete()
    db.commit()
    logger.info(f"Cleaned up {count} expired idempotency keys")
    return count
