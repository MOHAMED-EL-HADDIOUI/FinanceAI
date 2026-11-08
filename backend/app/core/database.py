"""Engine, session factory, lifespan-safe init. No create_all at import time."""
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models import Base

log = logging.getLogger(__name__)

_pool_args: dict[str, object] = {"pool_pre_ping": True} if not settings.DATABASE_URL.startswith("sqlite") else {"connect_args": {"check_same_thread": False}}
engine = create_engine(settings.DATABASE_URL, **_pool_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Create schema only in non-production or when explicitly opted in. Production uses Alembic."""
    if settings.ENV == "production":
        log.info("Production: schema managed by Alembic, skipping create_all")
        return
    Base.metadata.create_all(bind=engine)
