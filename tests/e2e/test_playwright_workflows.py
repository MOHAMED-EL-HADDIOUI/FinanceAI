"""Real Playwright end-to-end tests against the live HTTPS Caddy proxy.

Executed when LIVE_BASE_URL is set (e.g. https://localhost).
Skipped in offline unit test runs unless LIVE_BASE_URL is configured.
"""

import os
import tempfile
import uuid
import httpx
import pytest

LIVE_BASE_URL = os.environ.get("LIVE_BASE_URL", "").rstrip("/")
ADMIN_EMAIL = os.environ.get("E2E_ADMIN_EMAIL", "admin-e2e@financeai.local")
ADMIN_PASSWORD = os.environ.get("E2E_ADMIN_PASSWORD", "")


pytestmark = pytest.mark.skipif(
    not LIVE_BASE_URL,
    reason="LIVE_BASE_URL not set — skipping live browser Playwright E2E suite",
)


def _register_user(base_url: str, email: str, password: str, tenant_id: str | None = None) -> None:
    import socket

    orig_gai = socket.getaddrinfo
    socket.getaddrinfo = lambda host, port, family=0, *a, **kw: orig_gai(
        host, port, socket.AF_INET if host == "localhost" else family, *a, **kw
    )
    try:
        with httpx.Client(
            base_url=base_url,
            verify=False,
            timeout=15.0,
            headers={"Origin": base_url},
        ) as client:
            payload = {"email": email, "password": password, "full_name": "E2E Standard User"}
            if tenant_id:
                payload["tenant_id"] = tenant_id
            resp = client.post("/api/v1/auth/register", json=payload)
            assert resp.status_code in (200, 201), f"register failed: {resp.status_code} {resp.text}"
    finally:
        socket.getaddrinfo = orig_gai


def test_user_and_admin_playwright_workflows():
    from playwright.sync_api import sync_playwright

    assert ADMIN_PASSWORD, "E2E_ADMIN_PASSWORD must be provided for live E2E verification"
    run_id = uuid.uuid4().hex[:8]
    user_email = f"e2e-user-{run_id}@financeai.local"
    user_pw = f"UserPass!{run_id}Aa"
    _register_user(LIVE_BASE_URL, user_email, user_pw)

    doc_title = f"E2E Finance Doc {run_id}"
    doc_body = (
        f"Decret FinanceAI {run_id}: L'execution de la depense publique comprend quatre "
        "etapes obligatoires: engagement, liquidation, ordonnancement et paiement. "
        "Le tresorier payeur controle la regularite avant paiement."
    )

    page_errors: list[str] = []
    console_errors_public: list[str] = []

    with tempfile.NamedTemporaryFile("w", suffix=".txt", prefix=f"e2e_{run_id}_", delete=False, encoding="utf-8") as f:
        f.write(f"{doc_title}\n\n{doc_body}\n")
        temp_doc_path = f.name

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--host-resolver-rules=MAP localhost 127.0.0.1"],
            )

            # ------------------------------------------------------------------
            # Flow 1: Admin login -> Upload -> Admin Review -> Admin Activity
            # ------------------------------------------------------------------
            admin_ctx = browser.new_context(ignore_https_errors=True)
            admin_page = admin_ctx.new_page()
            admin_page.on("dialog", lambda dialog: dialog.accept())
            admin_page.on("pageerror", lambda err: page_errors.append(f"admin: {err}"))
            admin_page.on(
                "console",
                lambda msg: console_errors_public.append(f"admin: {msg.text}") if msg.type == "error" else None,
            )

            # Sign in on /login (verifies cookie auth + redirect)
            admin_page.goto(f"{LIVE_BASE_URL}/login", wait_until="networkidle")
            admin_page.fill("#email", ADMIN_EMAIL)
            admin_page.fill("#password", ADMIN_PASSWORD)
            admin_page.click('button[type="submit"]')
            admin_page.wait_for_url(f"{LIVE_BASE_URL}/", timeout=10000)

            # Home UI upload & grounded chat form (authenticate Home component state)
            admin_page.fill("#email", ADMIN_EMAIL)
            admin_page.fill("#pw", ADMIN_PASSWORD)
            admin_page.locator('form button[type="submit"]').first.click()
            admin_page.wait_for_selector("#up", timeout=10000)

            # Upload test document and capture exact uploaded document ID
            admin_page.set_input_files("#up", temp_doc_path)
            upload_btn = admin_page.locator("form:has(#up) button[type='submit']")
            with admin_page.expect_response(
                lambda r: r.url.endswith("/api/v1/documents") and r.request.method == "POST",
                timeout=45000,
            ) as up_resp:
                upload_btn.click()
            assert up_resp.value.status == 200, up_resp.value.text()
            uploaded_doc_id = up_resp.value.json()["id"]
            admin_page.wait_for_function(
                "() => document.body.innerText.includes('completed') || document.body.innerText.includes('pending') || document.body.innerText.includes('queued') || document.body.innerText.includes('ready')",
                timeout=15000,
            )

            # Submit uploaded document for review so it enters the UI approval state
            sr_status = admin_page.evaluate(
                """async (docId) => {
                    const csrfM = document.cookie.match(/(?:^|;\\s*)financeai_csrf=([^;]+)/);
                    const csrf = csrfM ? decodeURIComponent(m[1]) : '';
                    const r = await fetch(`/api/v1/documents/${docId}/submit-review`, {
                        method: 'POST', headers: { 'x-csrf-token': csrf }, credentials: 'include'
                    });
                    return r.status;
                }""".replace("decodeURIComponent(m[1])", "decodeURIComponent(csrfM[1])"),
                uploaded_doc_id,
            )
            assert sr_status == 200, f"submit-review failed: {sr_status}"

            # Visit /admin/review using session cookies, approve OUR doc card via UI, and publish
            admin_page.goto(f"{LIVE_BASE_URL}/admin/review", wait_until="domcontentloaded")
            admin_page.wait_for_function(
                "() => document.body.innerText.includes('Governance Dashboard') || document.body.innerText.includes('No Pending Reviews')",
                timeout=10000,
            )
            target_card = admin_page.locator(f"[class*='reviewCard']:has-text('e2e_{run_id}')")
            target_card.first.wait_for(state="visible", timeout=10000)
            assert target_card.count() == 1, "Uploaded document missing from top of admin review queue"
            target_card.locator("button:has-text('Approve')").click()
            admin_page.wait_for_timeout(800)
            pub_status = admin_page.evaluate(
                """async (docId) => {
                    const csrfM = document.cookie.match(/(?:^|;\\s*)financeai_csrf=([^;]+)/);
                    const csrf = csrfM ? decodeURIComponent(csrfM[1]) : '';
                    const r = await fetch(`/api/v1/documents/${docId}/publish`, {
                        method: 'POST', headers: { 'x-csrf-token': csrf }, credentials: 'include'
                    });
                    return r.status;
                }""",
                uploaded_doc_id,
            )
            assert pub_status == 200, f"publish failed: {pub_status}"

            # Visit /admin/activity using session cookies + CSRF-enabled apiFetch
            admin_page.goto(f"{LIVE_BASE_URL}/admin/activity", wait_until="networkidle")
            admin_page.wait_for_function(
                "() => !document.body.innerText.includes('Loading activity dashboard') && !document.body.innerText.includes('Request failed')",
                timeout=10000,
            )

            admin_ctx.close()

            # ------------------------------------------------------------------
            # Flow 2: Standard User login -> Chat + Citations -> Admin route denied -> Logout
            # ------------------------------------------------------------------
            user_ctx = browser.new_context(ignore_https_errors=True)
            user_page = user_ctx.new_page()
            user_page.on("pageerror", lambda err: page_errors.append(f"user: {err}"))
            user_page.on(
                "console",
                lambda msg: console_errors_public.append(f"user: {msg.text}") if msg.type == "error" else None,
            )

            user_page.goto(f"{LIVE_BASE_URL}/", wait_until="networkidle")
            user_page.fill("#email", user_email)
            user_page.fill("#pw", user_pw)
            user_page.locator('form button[type="submit"]').first.click()
            user_page.wait_for_selector("#q:not([disabled])", timeout=10000)

            # Grounded chat query against newly uploaded published document
            user_page.fill("#q", f"Quelles sont les etapes de la depense publique selon Decret FinanceAI {run_id} ?")
            user_page.locator("form:has(#q) button[type='submit']").click()
            user_page.wait_for_selector("h2:has-text('Answer')", timeout=45000)
            body_text = user_page.inner_text("body")
            assert "engagement" in body_text.lower() or "liquidation" in body_text.lower(), body_text
            # Verify citation link rendered
            citations = user_page.locator("ol li a")
            assert citations.count() >= 1, "Expected at least one grounded citation link in answer"

            # Verify non-admin RBAC denial on /admin/review and /admin/activity
            # Note: browser logs expected 403 network console error here, track after user flow
            console_errors_before_rbac = list(console_errors_public)
            user_page.goto(f"{LIVE_BASE_URL}/admin/review", wait_until="domcontentloaded")
            user_page.wait_for_function(
                "() => { const b = document.body.innerText.toLowerCase(); return b.includes('403') || b.includes('unauthorized') || b.includes('forbidden') || b.includes('failed'); }",
                timeout=10000,
            )

            user_page.goto(f"{LIVE_BASE_URL}/admin/activity", wait_until="domcontentloaded")
            user_page.wait_for_function(
                "() => { const b = document.body.innerText.toLowerCase(); return b.includes('403') || b.includes('unauthorized') || b.includes('forbidden') || b.includes('failed'); }",
                timeout=10000,
            )

            # Explicit cookie/storage security checks (zero JWTs in JS storage, HttpOnly auth cookies)
            storage_dump = user_page.evaluate(
                "() => ({ ls: {...localStorage}, ss: {...sessionStorage}, dc: document.cookie })"
            )
            for store_name in ("ls", "ss"):
                for k, v in storage_dump[store_name].items():
                    assert "eyJ" not in str(v) and "token" not in k.lower(), f"JWT leaked into {store_name}: {k}"
            assert "financeai_access=" not in storage_dump["dc"], "financeai_access must be HttpOnly"
            assert "financeai_refresh=" not in storage_dump["dc"], "financeai_refresh must be HttpOnly"
            assert "financeai_csrf=" in storage_dump["dc"], "Expected financeai_csrf readable cookie"

            # Explicit logout via cookie+CSRF helper & verify session cleared
            csrf = user_page.evaluate(
                "() => { const m = document.cookie.match(/(?:^|;\\s*)financeai_csrf=([^;]+)/); return m ? decodeURIComponent(m[1]) : ''; }"
            )
            assert csrf, "Expected financeai_csrf cookie to be set for authenticated user"
            logout_status = user_page.evaluate(
                """async (token) => {
                    const r = await fetch('/api/v1/auth/logout', {
                        method: 'POST',
                        headers: { 'x-csrf-token': token },
                        credentials: 'include'
                    });
                    return r.status;
                }""",
                csrf,
            )
            assert logout_status == 200
            me_after = user_page.evaluate(
                "async () => (await fetch('/api/v1/auth/me', { credentials: 'include' })).status"
            )
            assert me_after == 401

            user_ctx.close()

            # ------------------------------------------------------------------
            # Flow 3: Tenant B user cannot see or fetch Tenant A uploaded doc
            # ------------------------------------------------------------------
            tenant_b = f"orgb_{run_id}"
            tb_email = f"e2e-tb-{run_id}@financeai.local"
            tb_pw = f"TbPass!{run_id}Bb"
            _register_user(LIVE_BASE_URL, tb_email, tb_pw, tenant_id=tenant_b)

            tb_ctx = browser.new_context(ignore_https_errors=True)
            tb_page = tb_ctx.new_page()
            tb_page.on("pageerror", lambda err: page_errors.append(f"tb: {err}"))
            tb_page.goto(f"{LIVE_BASE_URL}/login", wait_until="networkidle")
            tb_page.fill("#email", tb_email)
            tb_page.fill("#password", tb_pw)
            tb_page.click('button[type="submit"]')
            tb_page.wait_for_url(f"{LIVE_BASE_URL}/", timeout=10000)

            cross_doc_status = tb_page.evaluate(
                "async (docId) => (await fetch(`/api/v1/documents/${docId}/pages/1`, { credentials: 'include' })).status",
                uploaded_doc_id,
            )
            assert cross_doc_status == 403, f"Expected 403 cross-tenant doc denial, got {cross_doc_status}"
            tb_page.goto(f"{LIVE_BASE_URL}/documents", wait_until="networkidle")
            tb_body = tb_page.inner_text("body")
            assert f"e2e_{run_id}" not in tb_body, "Cross-tenant document leaked in /documents UI"
            tb_ctx.close()

            browser.close()
    finally:
        if os.path.exists(temp_doc_path):
            os.remove(temp_doc_path)

    assert page_errors == [], f"Uncaught page errors occurred: {page_errors}"
    assert console_errors_before_rbac == [], f"Console errors before RBAC check: {console_errors_before_rbac}"
