"""Comprehensive endpoint coverage, RBAC, isolation, proxy security, exports, and concurrency tests."""
import io
import uuid
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/v1/auth/session", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_auth_register_change_password_reauth_and_sessions():
    unique_email = f"reg_{uuid.uuid4().hex[:8]}@financeai.test"
    with TestClient(app) as client:
        # Short password rejected
        bad_reg = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "short"})
        assert bad_reg.status_code == 400

        # Valid registration creates USER
        ok_reg = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "Password123!"})
        assert ok_reg.status_code == 200, ok_reg.text
        assert ok_reg.json()["email"] == unique_email

        # Duplicate email rejected
        dup_reg = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "Password123!"})
        assert dup_reg.status_code == 409

        # Login & check /sessions/me
        hdrs = _login(client, unique_email, "Password123!")
        sess_res = client.get("/api/v1/sessions/me", headers=hdrs)
        assert sess_res.status_code == 200
        assert len(sess_res.json()) >= 1

        # Change password requires valid current_password (re-authentication)
        wrong_cur = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "WrongPassword!", "new_password": "NewPassword456!"},
            headers=hdrs,
        )
        assert wrong_cur.status_code == 401

        # Reusing same password or short password rejected
        same_pw = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "Password123!", "new_password": "Password123!"},
            headers=hdrs,
        )
        assert same_pw.status_code == 400

        short_pw = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "Password123!", "new_password": "123"},
            headers=hdrs,
        )
        assert short_pw.status_code == 400

        # Valid re-authenticated password change succeeds and revokes prior session
        chg = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "Password123!", "new_password": "NewPassword456!"},
            headers=hdrs,
        )
        assert chg.status_code == 200 and chg.json()["changed"] is True

        # Old token must be revoked after password change
        with TestClient(app) as old_client:
            assert old_client.get("/api/v1/auth/me", headers=hdrs).status_code == 401

        # New password works
        new_hdrs = _login(client, unique_email, "NewPassword456!")
        assert client.get("/api/v1/auth/me", headers=new_hdrs).status_code == 200


def test_conversations_isolation_and_real_pdf_excel_exports():
    u1_email = f"iso1_{uuid.uuid4().hex[:8]}@financeai.test"
    u2_email = f"iso2_{uuid.uuid4().hex[:8]}@financeai.test"
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/register", json={"email": u1_email, "password": "Password123!"}).status_code == 200
        assert client.post("/api/v1/auth/register", json={"email": u2_email, "password": "Password123!"}).status_code == 200
        h1 = _login(client, u1_email, "Password123!")
        h2 = _login(client, u2_email, "Password123!")

        chat_res = client.post(
            "/api/v1/chat/completions",
            json={"question": "Quelles sont les étapes de la dépense publique ?"},
            headers=h1,
        )
        assert chat_res.status_code == 200, chat_res.text
        cid = chat_res.json()["conversation_id"]

        # Owner lists conversations
        list_u1 = client.get("/api/v1/conversations", headers=h1)
        assert list_u1.status_code == 200
        assert any(c["id"] == cid for c in list_u1.json())

        # Other user cannot list or read or append to u1's conversation
        list_u2 = client.get("/api/v1/conversations", headers=h2)
        assert not any(c["id"] == cid for c in list_u2.json())
        assert client.get(f"/api/v1/conversations/{cid}", headers=h2).status_code == 403
        assert client.post(
            "/api/v1/chat/completions",
            json={"question": "follow up", "conversation_id": cid},
            headers=h2,
        ).status_code == 403

        # Non-owner export forbidden (403)
        assert client.post(f"/api/v1/conversations/{cid}/export/pdf", headers=h2).status_code == 403
        assert client.post(f"/api/v1/conversations/{cid}/export/excel", headers=h2).status_code == 403

        # Owner export MUST succeed (200) and return valid PDF and XLSX payloads
        pdf_res = client.post(f"/api/v1/conversations/{cid}/export/pdf", headers=h1)
        assert pdf_res.status_code == 200, pdf_res.text
        assert pdf_res.headers["content-type"].startswith("application/pdf")
        assert pdf_res.content.startswith(b"%PDF-")

        xlsx_res = client.post(f"/api/v1/conversations/{cid}/export/excel", headers=h1)
        assert xlsx_res.status_code == 200, xlsx_res.text
        assert "spreadsheetml" in xlsx_res.headers["content-type"]
        assert xlsx_res.content.startswith(b"PK")


def test_admin_system_and_evaluation_routes_rbac(monkeypatch):
    # Unit test should not stall waiting on external NVIDIA NIM HTTP calls
    monkeypatch.setattr(settings, "NVIDIA_API_KEY", "")

    with TestClient(app) as anon:
        assert anon.get("/api/suggestions").status_code == 401
        assert anon.get("/api/v1/evaluation/dataset").status_code == 401

    with TestClient(app) as client:
        uh = _login(client, "user@financeai.demo", "User123!")
        mh = _login(client, "manager@financeai.demo", "Manager123!")
        ah = _login(client, "admin@financeai.demo", "Admin123!")

        # USER denied admin endpoints
        for ep in [
            "/api/v1/admin/feedback",
            "/api/v1/admin/audit-events",
            "/api/v1/admin/dashboard",
            "/api/v1/admin/audit-logs",
            "/api/v1/system/diagnostics/nvidia",
            "/api/v1/admin/embeddings/info",
            "/api/v1/admin/embedding-info",
            "/api/v1/admin/llm-info",
        ]:
            assert client.get(ep, headers=uh).status_code == 403, f"Expected 403 for USER on {ep}"

        for ep in ["/api/v1/admin/reindex", "/api/v1/evaluation/benchmark"]:
            assert client.post(ep, headers=uh).status_code == 403, f"Expected 403 for USER on {ep}"

        # ADMIN allowed on all admin/system/eval endpoints
        assert isinstance(client.get("/api/v1/admin/feedback", headers=ah).json(), list)
        assert isinstance(client.get("/api/v1/admin/audit-events", headers=ah).json(), list)
        assert "documents" in client.get("/api/v1/admin/dashboard", headers=ah).json()
        assert "documents" in client.get("/api/v1/admin/dashboard", headers=mh).json()
        assert isinstance(client.get("/api/v1/admin/audit-logs", headers=ah).json(), list)
        assert client.get("/api/v1/system/diagnostics/nvidia", headers=ah).status_code == 200
        assert client.get("/api/v1/admin/embeddings/info", headers=ah).json().get("loaded") is True
        assert client.get("/api/v1/admin/embedding-info", headers=ah).status_code == 200
        assert client.get("/api/v1/admin/llm-info", headers=ah).status_code == 200

        reidx = client.post("/api/v1/admin/reindex", headers=ah)
        assert reidx.status_code == 200 and reidx.json()["reindexed"] >= 0

        sug = client.get("/api/suggestions?language=fr&limit=3", headers=uh)
        assert sug.status_code == 200 and len(sug.json()["suggestions"]) <= 3

        ds = client.get("/api/v1/evaluation/dataset", headers=uh)
        assert ds.status_code == 200 and "questions" in ds.json()

        bench = client.post("/api/v1/evaluation/benchmark", headers=ah)
        assert bench.status_code == 200 and "configs" in bench.json()


def test_trusted_proxy_ip_extraction_and_spoof_rejection():
    from starlette.requests import Request

    from app.core.middleware import extract_client_ip

    def _make_req(peer_ip: str, headers: dict[str, str]) -> Request:
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/api/v1/auth/session",
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
            "client": (peer_ip, 12345),
        }
        return Request(scope)

    # Untrusted public IP trying to spoof forwarded headers must be ignored
    spoofed = _make_req("203.0.113.5", {"X-Real-IP": "8.8.8.8", "X-Forwarded-For": "1.1.1.1"})
    assert extract_client_ip(spoofed) == "203.0.113.5"

    # Trusted proxy (Docker bridge CIDR) forwarding Caddy X-Real-IP honors real client, ignores forged XFF prefix
    proxied = _make_req("172.18.0.5", {"X-Real-IP": "198.51.100.7", "X-Forwarded-For": "1.1.1.1, 198.51.100.7"})
    assert extract_client_ip(proxied) == "198.51.100.7"

    # Trusted proxy using multi-hop XFF without X-Real-IP picks rightmost non-proxy hop
    xff_only = _make_req("172.18.0.5", {"X-Forwarded-For": "1.1.1.1, 198.51.100.9, 10.0.0.4"})
    assert extract_client_ip(xff_only) == "198.51.100.9"


def test_endpoint_specific_auth_rate_limits():
    with TestClient(app) as client:
        # /auth/forgot limit defaults to 5/window
        codes_forgot = [
            client.post("/api/v1/auth/forgot", json={"email": "nobody@financeai.test"}).status_code
            for _ in range(7)
        ]
        assert codes_forgot[:5] == [200] * 5
        assert codes_forgot[5:] == [429, 429]

        # /auth/session limit defaults to 10/window (independent bucket from /forgot)
        codes_login = [
            client.post("/api/v1/auth/session", json={"email": f"none_{i}@financeai.test", "password": "bad"}).status_code
            for i in range(12)
        ]
        assert codes_login[:10] == [401] * 10
        assert codes_login[10:] == [429, 429]


def test_metrics_prometheus_scrape_token_auth(monkeypatch):
    monkeypatch.setattr(settings, "METRICS_SCRAPE_TOKEN", "prod-scrape-secret-token-32-bytes-minimum")
    with TestClient(app) as client:
        # No token -> 401
        assert client.get("/metrics").status_code == 401
        # Wrong token -> 401
        assert client.get("/metrics", headers={"Authorization": "Bearer wrong-token"}).status_code == 401
        # Valid Prometheus scrape token -> 200
        ok = client.get("/metrics", headers={"Authorization": "Bearer prod-scrape-secret-token-32-bytes-minimum"})
        assert ok.status_code == 200
        assert "financeai_" in ok.text


def test_docx_upload_and_ingestion():
    import docx

    d = docx.Document()
    unique_phrase = f"Ordonnancement comptable DOCX {uuid.uuid4().hex}"
    d.add_paragraph(unique_phrase)
    buf = io.BytesIO()
    d.save(buf)

    with TestClient(app) as client:
        ah = _login(client, "admin@financeai.demo", "Admin123!")
        up = client.post(
            "/api/v1/documents",
            files={
                "file": (
                    "treasury_docx.docx",
                    buf.getvalue(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            headers=ah,
        )
        assert up.status_code == 200, up.text
        data = up.json()
        assert data["processing_status"] == "ready"
        assert data["chunks"] >= 1
        page = client.get(f"/api/v1/documents/{data['id']}/pages/1", headers=ah)
        assert page.status_code == 200
        assert unique_phrase in page.json()["content"]


def test_concurrent_idempotency_chat_requests():
    idem_key = f"conc-{uuid.uuid4().hex}"
    with TestClient(app) as client:
        hdrs = _login(client, "user@financeai.demo", "User123!")
        req_headers = {**hdrs, "Idempotency-Key": idem_key}

        def send_req(_):
            return client.post(
                "/api/v1/chat/completions",
                json={"question": "Concurrent idempotency test question"},
                headers=req_headers,
            )

        with ThreadPoolExecutor(max_workers=5) as pool:
            responses = list(pool.map(send_req, range(5)))

        assert all(r.status_code == 200 for r in responses), [r.text for r in responses]
        conv_ids = {r.json()["conversation_id"] for r in responses}
        assert len(conv_ids) == 1
