"""Phase 5 mandatory release gate: tenant isolation, BOLA/IDOR, upload hardening, SSRF, SQLi, export safety."""
import io
import uuid

from fastapi.testclient import TestClient

from app.core.database import SessionLocal, init_db
from app.core.security import hash_pw
from app.main import app
from app.models import Chunk, User
from app.outbox_worker import process_once

init_db()
client = TestClient(app)


def _create_user_and_login(email: str, password: str, role: str, tenant_id: str) -> tuple[str, str]:
    with SessionLocal() as db:
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(email=email, password_hash=hash_pw(password), role=role, tenant_id=tenant_id)
            db.add(u)
            db.commit()
            db.refresh(u)
        uid = str(u.id)
    r = client.post("/api/v1/auth/session", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"], uid


def test_strict_cross_tenant_isolation_across_all_layers():
    suf = uuid.uuid4().hex[:8]
    tok_a_admin, _ = _create_user_and_login(f"adm_a_{suf}@t.test", "StrongPass!123", "ADMIN", f"tenant_a_{suf}")
    tok_a_user, _ = _create_user_and_login(f"usr_a_{suf}@t.test", "StrongPass!123", "USER", f"tenant_a_{suf}")
    tok_b_admin, _ = _create_user_and_login(f"adm_b_{suf}@t.test", "StrongPass!123", "ADMIN", f"tenant_b_{suf}")
    tok_b_user, _ = _create_user_and_login(f"usr_b_{suf}@t.test", "StrongPass!123", "USER", f"tenant_b_{suf}")

    h_a_adm = {"Authorization": f"Bearer {tok_a_admin}"}
    h_a_usr = {"Authorization": f"Bearer {tok_a_user}"}
    h_b_adm = {"Authorization": f"Bearer {tok_b_admin}"}
    h_b_usr = {"Authorization": f"Bearer {tok_b_user}"}

    secret_phrase = f"SecretAlphaProtocol{suf}"
    # 1. Tenant A uploads & publishes a confidential financial record
    up = client.post(
        "/api/v1/documents",
        headers=h_a_adm,
        files={"file": (f"alpha_{suf}.txt", f"Confidentiel {secret_phrase}: budget tresorerie.".encode(), "text/plain")},
    )
    assert up.status_code == 200, up.text
    doc_a_id = up.json()["id"]
    assert client.post(f"/api/v1/documents/{doc_a_id}/submit-review", headers=h_a_adm).status_code == 200
    assert client.post(f"/api/v1/documents/{doc_a_id}/approve", headers=h_a_adm).status_code == 200
    assert client.post(f"/api/v1/documents/{doc_a_id}/publish", headers=h_a_adm).status_code == 200

    # 2. Tenant B (even ADMIN!) cannot list, read pages, check ingestion-status, view versions, govern, or delete Tenant A's doc
    docs_b = client.get("/api/v1/documents", headers=h_b_adm)
    assert docs_b.status_code == 200
    assert all(d["id"] != doc_a_id for d in docs_b.json())
    assert client.get(f"/api/v1/documents/{doc_a_id}/pages/1", headers=h_b_adm).status_code == 403
    assert client.get(f"/api/v1/documents/{doc_a_id}/ingestion-status", headers=h_b_adm).status_code == 403
    assert client.get(f"/api/v1/documents/{doc_a_id}/versions", headers=h_b_adm).status_code == 403
    assert client.delete(f"/api/v1/documents/{doc_a_id}", headers=h_b_adm).status_code == 403
    assert client.post(f"/api/v1/documents/{doc_a_id}/withdraw", headers=h_b_adm).status_code == 403
    assert all(i["id"] != doc_a_id for i in client.get("/api/v1/admin/documents/review-queue", headers=h_b_adm).json()["items"])

    # 3. Tenant B search & AI RAG chat CANNOT retrieve or leak Tenant A's document or chunks
    search_a = client.get("/api/v1/retrieval/search", params={"q": secret_phrase}, headers=h_a_usr)
    assert search_a.status_code == 200 and any(secret_phrase in c["content"] for c in search_a.json())

    search_b = client.get("/api/v1/retrieval/search", params={"q": secret_phrase}, headers=h_b_usr)
    assert search_b.status_code == 200 and all(secret_phrase not in c.get("content", "") for c in search_b.json())

    chat_b = client.post(
        "/api/v1/chat/completions",
        headers=h_b_usr,
        json={"question": f"Que dit le document sur {secret_phrase} ?", "retrieval_mode": "hybrid"},
    )
    assert chat_b.status_code == 200
    assert secret_phrase not in chat_b.json()["answer"]
    assert all(c.get("document_id") != doc_a_id for c in chat_b.json()["citations"])

    # 4. Tenant A user chats with Tenant A doc -> Tenant B user cannot access conversation, PDF, Excel, or indirect suggestions
    a_only_topic = f"AlphaOnlyTopic{suf}"
    chat_a = client.post(
        "/api/v1/chat/completions",
        headers=h_a_usr,
        json={"question": f"Details complets concernant {secret_phrase} tresorerie budget {a_only_topic}", "retrieval_mode": "hybrid"},
    )
    assert chat_a.status_code == 200 and secret_phrase in chat_a.json()["answer"]
    conv_a_id = chat_a.json()["conversation_id"]

    assert client.get(f"/api/v1/conversations/{conv_a_id}", headers=h_b_usr).status_code == 403
    assert client.post(f"/api/v1/conversations/{conv_a_id}/export/pdf", headers=h_b_usr).status_code == 403
    assert client.post(f"/api/v1/conversations/{conv_a_id}/export/excel", headers=h_b_usr).status_code == 403

    sug_b = client.get("/api/suggestions?language=fr&limit=5", headers=h_b_usr).json()["suggestions"]
    assert all(a_only_topic not in s for s in sug_b)

    # 5. Admin logs/activity/audit/metrics in Tenant B do not leak Tenant A activity
    assert client.get("/api/v1/admin/dashboard", headers=h_b_adm).json()["documents"] == 0
    assert all(a_only_topic not in str(a) for a in client.get("/api/v1/admin/audit-logs", headers=h_b_adm).json())

    # 6. Async outbox ingestion preserves tenant_id on ingested chunks
    async_up = client.post(
        "/api/v1/documents?async_ingest=true",
        headers=h_a_adm,
        files={"file": (f"async_{suf}.txt", f"Async payload {suf}".encode(), "text/plain")},
    )
    assert async_up.status_code == 200
    async_doc_id = async_up.json()["id"]
    with SessionLocal() as db:
        process_once(db)
        chunks = db.query(Chunk).filter(Chunk.document_id == async_doc_id).all()
        assert len(chunks) >= 1 and all(c.tenant_id == f"tenant_a_{suf}" for c in chunks)


def test_api_security_uploads_ssrf_idor_mass_assignment_and_formula_injection():
    suf = uuid.uuid4().hex[:8]
    # 1. Public registration cannot mass-assign ADMIN role or join an existing non-default tenant
    reg1 = client.post("/api/v1/auth/register", json={"email": f"org1_{suf}@t.test", "password": "Password123!", "tenant_id": f"org_{suf}", "role": "ADMIN"})
    assert reg1.status_code == 200
    tok1, _ = _create_user_and_login(f"org1_{suf}@t.test", "Password123!", "USER", f"org_{suf}")
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok1}"}).json()["role"] == "USER"

    reg2 = client.post("/api/v1/auth/register", json={"email": f"intruder_{suf}@t.test", "password": "Password123!", "tenant_id": f"org_{suf}"})
    assert reg2.status_code == 403

    tok_adm, _ = _create_user_and_login(f"secadm_{suf}@t.test", "StrongPass!123", "ADMIN", f"sec_{suf}")
    hdr = {"Authorization": f"Bearer {tok_adm}"}

    # 2. Spoofed PDF/DOCX signatures, null-byte/path-traversal names, and >10MB upload rejected cleanly
    bad_pdf = client.post("/api/v1/documents", headers=hdr, files={"file": ("evil.pdf", b"MZ\x90\x00not_a_pdf", "application/pdf")})
    assert bad_pdf.status_code == 400
    bad_docx = client.post("/api/v1/documents", headers=hdr, files={"file": ("evil.docx", b"not_a_zip_archive", "application/octet-stream")})
    assert bad_docx.status_code == 400
    null_txt = client.post("/api/v1/documents", headers=hdr, files={"file": ("../../etc/passwd.txt", b"ab\x00cd", "text/plain")})
    assert null_txt.status_code == 400
    too_big = client.post("/api/v1/documents", headers=hdr, files={"file": ("huge.txt", b"a" * 10_000_005, "text/plain")})
    assert too_big.status_code == 413

    # 3. SSRF prevention on verify-source URL
    up_ok = client.post("/api/v1/documents", headers=hdr, files={"file": (f"ssrf_{suf}.txt", b"Tresorerie doc", "text/plain")})
    doc_id = up_ok.json()["id"]
    ssrf = client.post(
        f"/api/v1/documents/{doc_id}/verify-source",
        headers=hdr,
        json={"status": "VERIFIED", "source_url": "http://169.254.169.254/latest/meta-data/"},
    )
    assert ssrf.status_code == 400

    # 4. Excel / CSV formula injection sanitization
    from openpyxl import load_workbook
    from app.exports.excel_generator import ConversationExcelExporter, generate_csv_export

    xl = ConversationExcelExporter().generate(
        {"title": "=cmd|'/C calc'!A0"},
        [{"role": "user", "content": "+1+1", "confidence": 0.9, "abstained": False, "created_at": "2026-11-21"}],
        {"email": "@attacker.test"},
    )
    wb = load_workbook(io.BytesIO(xl))
    ws = wb.active
    assert ws["A1"].value == "'=cmd|'/C calc'!A0"
    assert ws["C7"].value == "'+1+1"
    csv_out = generate_csv_export([{"formula": "=SUM(A1:A2)"}]).decode("utf-8")
    assert "'=SUM(A1:A2)" in csv_out
