"""Idempotency Key Handler: deduplicates mutating POST operations by (user_id, method, path, Idempotency-Key)."""
import datetime
import hashlib
import json
import logging
import time
from typing import Any

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import IdempotencyKey

logger = logging.getLogger(__name__)


def _scoped_key(raw_key: str, path: str, method: str, user_id: str | None) -> str:
    scope = f"{user_id or 'anon'}:{method.upper()}:{path}:{raw_key}"
    return hashlib.sha256(scope.encode("utf-8")).hexdigest()


def get_cached_response(
    db: Session,
    idempotency_key: str,
    path: str,
    method: str,
    user_id: str | None = None,
) -> dict[str, Any] | None:
    """Return cached JSON dict if key exists, completed, and has not expired."""
    skey = _scoped_key(idempotency_key, path, method, user_id)
    record = db.query(IdempotencyKey).filter(IdempotencyKey.key == skey).first()
    if not record or record.status_code == 0:
        return None
    now_naive = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    exp = record.expires_at.replace(tzinfo=None) if record.expires_at.tzinfo else record.expires_at
    if exp < now_naive:
        db.delete(record)
        db.commit()
        return None
    logger.info("Idempotency cache hit", extra={"cache": "idempotency"})
    return json.loads(record.response_body)


def acquire_idempotency_key(
    db: Session,
    idempotency_key: str,
    path: str,
    method: str,
    user_id: str | None = None,
    ttl_hours: int = 24,
    wait_seconds: float = 10.0,
) -> dict[str, Any] | None:
    """Atomically claim an idempotency key; returns cached response on replay or waits on concurrent in-flight claim."""
    cached = get_cached_response(db, idempotency_key, path, method, user_id=user_id)
    if cached is not None:
        return cached

    skey = _scoped_key(idempotency_key, path, method, user_id)
    now_naive = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    claim = IdempotencyKey(
        key=skey,
        response_body="{}",
        status_code=0,
        request_path=path,
        request_method=method.upper(),
        user_id=user_id,
        created_at=now_naive,
        expires_at=now_naive + datetime.timedelta(hours=ttl_hours),
    )
    try:
        db.add(claim)
        db.commit()
        return None
    except IntegrityError:
        db.rollback()
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            db.expire_all()
            existing = db.query(IdempotencyKey).filter(IdempotencyKey.key == skey).first()
            if existing and existing.status_code != 0:
                logger.info("Idempotency concurrent replay hit", extra={"cache": "idempotency"})
                return json.loads(existing.response_body)
            time.sleep(0.05)
        raise HTTPException(409, "Concurrent request with same Idempotency-Key in progress") from None


def release_idempotency_key(
    db: Session,
    idempotency_key: str,
    path: str,
    method: str,
    user_id: str | None = None,
) -> None:
    """Delete an in-flight (status_code=0) claim if the handler raises before storing a response."""
    skey = _scoped_key(idempotency_key, path, method, user_id)
    try:
        db.query(IdempotencyKey).filter(
            IdempotencyKey.key == skey,
            IdempotencyKey.status_code == 0,
        ).delete()
        db.commit()
    except Exception:
        db.rollback()


def store_idempotent_response(
    db: Session,
    idempotency_key: str,
    response: dict[str, Any],
    path: str,
    method: str,
    user_id: str | None = None,
    status_code: int = 200,
    ttl_hours: int = 24,
) -> None:
    """Persist serialized response for an idempotency key (updates existing claim or inserts)."""
    skey = _scoped_key(idempotency_key, path, method, user_id)
    now_naive = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    body_json = json.dumps(response, default=str)
    try:
        existing = db.query(IdempotencyKey).filter(IdempotencyKey.key == skey).first()
        if existing:
            existing.response_body = body_json
            existing.status_code = status_code
            existing.expires_at = now_naive + datetime.timedelta(hours=ttl_hours)
            db.commit()
            return
        record = IdempotencyKey(
            key=skey,
            response_body=body_json,
            status_code=status_code,
            request_path=path,
            request_method=method.upper(),
            user_id=user_id,
            created_at=now_naive,
            expires_at=now_naive + datetime.timedelta(hours=ttl_hours),
        )
        db.add(record)
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.info("Concurrent idempotency key insert ignored")
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to persist idempotency key: %s", str(exc)[:120])


def cleanup_expired_keys(db: Session) -> int:
    now_naive = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    count = db.query(IdempotencyKey).filter(IdempotencyKey.expires_at < now_naive).delete()
    db.commit()
    return count
