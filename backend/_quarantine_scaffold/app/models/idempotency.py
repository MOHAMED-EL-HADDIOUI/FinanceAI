"""
Idempotency Key Model
Phase 1 - Production Blockers
"""
from datetime import datetime, timedelta
from sqlalchemy import Column, String, DateTime, JSON
from sqlalchemy.dialects.postgresql import JSONB

from app.models import Base


class IdempotencyKey(Base):
    """
    Stores idempotency keys for mutation operations
    
    Usage:
        POST /api/v1/documents
        Headers:
            Idempotency-Key: uuid-or-unique-string
    
    If the same key is sent within 24h, the cached response is returned
    without re-executing the operation.
    """
    __tablename__ = "idempotency_keys"
    
    key = Column(String(255), primary_key=True, index=True)
    response_body = Column(JSONB if "postgresql" in str(Base.metadata.bind) else JSON, nullable=False)
    request_path = Column(String(500), nullable=False)
    request_method = Column(String(10), nullable=False)
    user_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)
    
    def __repr__(self):
        return f"<IdempotencyKey key={self.key} expires={self.expires_at}>"
    
    @classmethod
    def create(cls, key: str, response: dict, path: str, method: str, user_id: str = None, ttl_hours: int = 24):
        """Create idempotency key with automatic expiration"""
        return cls(
            key=key,
            response_body=response,
            request_path=path,
            request_method=method,
            user_id=user_id,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=ttl_hours)
        )
    
    def is_expired(self) -> bool:
        """Check if key has expired"""
        return datetime.utcnow() > self.expires_at
