"""Engine, session factory, lifespan-safe init, and deadlock-safe transaction commit helper."""
import logging
import secrets
import time

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models import Base

log = logging.getLogger(__name__)

_db_url = settings.DATABASE_URL
if _db_url.startswith("postgresql://"):
    _db_url = _db_url.replace("postgresql://", "postgresql+psycopg://", 1)

_pool_args: dict[str, object] = (
    {"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20, "pool_recycle": 1800}
    if not _db_url.startswith("sqlite")
    else {"connect_args": {"check_same_thread": False}}
)
engine = create_engine(_db_url, **_pool_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def commit_with_retry(db, max_attempts: int = 3) -> None:
    """Commit transaction, retrying transient deadlock/lock errors with jittered backoff."""
    for attempt in range(max_attempts):
        try:
            db.commit()
            return
        except OperationalError as exc:
            msg = str(exc).lower()
            is_retryable = any(tok in msg for tok in ("deadlock", "locked", "serialization failure", "40001", "40p01"))
            if not is_retryable or attempt >= max_attempts - 1:
                db.rollback()
                raise
            time.sleep(0.02 * (2 ** attempt) + secrets.SystemRandom().uniform(0, 0.02))


def init_db():
    """Create schema only in non-production. Production uses versioned SQL migrations (python -m app.migrate)."""
    if settings.ENV == "production":
        log.info("Production: schema managed by app.migrate SQL migrations, skipping create_all")
        return
    Base.metadata.create_all(bind=engine)
