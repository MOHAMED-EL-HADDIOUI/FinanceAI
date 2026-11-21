"""Thin application factory. Business logic lives in routers/services; no create_all at import."""
import hashlib
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import logging_config as _logging_config  # noqa: F401 - configure structured JSON logging early
from app.core.config import settings, validate_production
from app.core.database import SessionLocal, engine, init_db
from app.core.exceptions import install_handlers
from app.core.middleware import (
    CsrfMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)
from app.core.security import hash_pw
from app.embeddings import get_embedding_provider
from app.models import Chunk, Document, User
from app.services import chunk_text, embed

log = logging.getLogger("financeai.app")

DEMO = [
    ("Guide de démonstration — Exécution de la dépense publique", "Dépenses publiques", "fr", "Les principales étapes de l'exécution de la dépense publique sont : l'engagement, la liquidation, l'ordonnancement et le paiement. L'engagement constate l'affectation des crédits. L'ordonnancement est l'acte par lequel l'ordonnateur donne l'ordre de payer."),
    ("Guide de démonstration — Trésorerie Générale", "Trésorerie générale", "fr", "La Trésorerie Générale du Royaume assure la gestion des deniers publics, le paiement des dépenses et la reddition des comptes. Elle centralise les recettes et exécute les paiements ordonnancés."),
    ("Demo Guide — Public Procurement", "Marchés publics", "en", "Public procurement in this demonstration guide is governed by principles of transparency, competition and equal treatment of bidders. Thresholds and procedures are described in the sample policy."),
    ("دليل تجريبي — الخزينة العامة", "Trésorerie générale", "ar", "الخزينة العامة للمملكة مسؤولة عن تدبير الأموال العمومية وأداء النفقات. تشمل مهامها تحصيل المداخيل وتنفيذ المدفوعات."),
    ("Guide de démonstration — Investissements publics", "Investissements publics", "fr", "Les investissements publics sont programmés dans le cadre de la loi de finances et suivis par indicateurs d'exécution budgétaire."),
]


def seed(db):
    if settings.ENV == "production":
        return
    if db.query(User).count() == 0:
        for email, role, pw in [
            ("admin@financeai.demo", "ADMIN", "Admin123!"),
            ("manager@financeai.demo", "DOCUMENT_MANAGER", "Manager123!"),
            ("reviewer@financeai.demo", "REVIEWER", "Reviewer123!"),
            ("user@financeai.demo", "USER", "User123!"),
        ]:
            db.add(User(email=email, role=role, password_hash=hash_pw(pw)))
        db.commit()
    if db.query(Document).count() == 0:
        for title, cat, lang, content in DEMO:
            doc = Document(
                title=title,
                category=cat,
                language=lang,
                content=content,
                is_demo=True,
                checksum=hashlib.sha256(content.encode()).hexdigest(),
                lifecycle_status="in_force",
                processing_status="ready",
            )
            db.add(doc)
            db.flush()
            prov = get_embedding_provider()
            for c in chunk_text(content, page=1):
                db.add(
                    Chunk(
                        document_id=doc.id,
                        page_number=c["page_number"],
                        chunk_index=c["chunk_index"],
                        content=c["content"],
                        content_hash=c["content_hash"],
                        language=lang,
                        embedding=json.dumps(embed(c["content"])),
                        embedding_model=prov.get_model_name(),
                        embedding_dim=prov.get_embedding_dimension(),
                    )
                )
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    issues = validate_production()
    if settings.ENV == "production" and issues:
        raise RuntimeError(f"Production config invalid: {issues}")
    init_db()
    if settings.SEED_DEMO and settings.ENV != "production":
        with SessionLocal() as db:
            seed(db)
    yield
    log.info("Graceful shutdown: draining database connection pool")
    engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="FinanceAI", version="1.0.0", lifespan=lifespan)
    origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"], allow_credentials=True)
    app.add_middleware(CsrfMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    install_handlers(app)
    from app.api.routers import admin, auth, chat, documents, governance, system

    app.include_router(auth.router)
    app.include_router(documents.router)
    app.include_router(chat.router)
    app.include_router(governance.router)
    app.include_router(admin.router)
    app.include_router(system.router)
    return app


app = create_app()
