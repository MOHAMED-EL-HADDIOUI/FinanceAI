"""Comprehensive verification suite for the 20 System Design Compliance Protocol concepts."""
import json
import logging
import pathlib
import re
import threading
import time
import uuid
from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, text

from app.core.cache import cache_clear_all, cache_get_or_set, cache_invalidate, get_cache_stats
from app.core.config import settings
from app.core.database import SessionLocal, commit_with_retry, engine
from app.core.ratelimit import check as rl_check
from app.core.ratelimit import reset as rl_reset
from app.core.resilience import (
    CircuitBreaker,
    ServiceUnavailableError,
    llm_breaker,
    reranker_breaker,
    resilient_post_json,
)
from app.logging_config import JsonLogFormatter, request_id_var
from app.main import app
from app.models import Chunk, Conversation, Document, Message, OutboxEvent
from app.outbox_worker import process_once
from app.providers.nvidia_llm import NvidiaLLMProvider
from app.providers.nvidia_reranker import NvidiaReranker


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    r = client.post("/api/v1/auth/session", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_1_dns_no_hardcoded_external_ips():
    app_dir = pathlib.Path(__file__).resolve().parents[1] / "app"
    ip_pat = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b")
    allowed_ips = {"127.0.0.1", "0.0.0.0", "127.0.0.0", "10.0.0.0", "172.16.0.0", "192.168.0.0", "169.254.0.0"}
    offenders = []
    for pyfile in app_dir.rglob("*.py"):
        content = pyfile.read_text(encoding="utf-8", errors="ignore")
        for m in ip_pat.finditer(content):
            ip = m.group(0)
            if ip not in allowed_ips and not ip.startswith("0."):
                offenders.append(f"{pyfile.name}:{ip}")
    assert not offenders, f"Hardcoded IPs found: {offenders}"


def test_2_and_3_health_ready_graceful_and_cdn_headers():
    with TestClient(app) as c:
        h = c.get("/health")
        assert h.status_code == 200 and h.json()["status"] == "ok"
        r = c.get("/ready")
        assert r.status_code == 200 and r.json()["status"] == "ready" and r.json()["db"] is True
        assert h.headers.get("cache-control") == "no-store"
        assert "Origin" in (h.headers.get("vary") or "")
        assert h.headers.get("x-request-id")

    caddy = (pathlib.Path(__file__).resolve().parents[2] / "infrastructure" / "proxy" / "Caddyfile").read_text(encoding="utf-8")
    assert "handle /_next/static/*" in caddy
    assert "immutable" in caddy
    dockerfile = (pathlib.Path(__file__).resolve().parents[1] / "Dockerfile").read_text(encoding="utf-8")
    assert "--timeout-graceful-shutdown" in dockerfile


def test_4_caching_hit_miss_invalidation_stampede_and_fail_open():
    cache_clear_all()
    calls = {"count": 0}

    def slow_loader():
        calls["count"] += 1
        time.sleep(0.05)
        return {"items": [1, 2, 3]}

    # Concurrent misses -> stampede protection invokes loader only ONCE
    results = []
    threads = [
        threading.Thread(target=lambda: results.append(cache_get_or_set("test_ns", "k1", slow_loader, ttl_seconds=60)))
        for _ in range(5)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert calls["count"] == 1
    assert len(results) == 5
    stats = get_cache_stats()
    assert stats["misses"] == 1 and stats["hits"] == 4
    assert stats["hit_ratio"] == 0.8

    # Invalidation bumps version and forces reload
    cache_invalidate("test_ns")
    cache_get_or_set("test_ns", "k1", slow_loader, ttl_seconds=60)
    assert calls["count"] == 2

    # Per-user keying prevents cross-user leakage
    v_a = cache_get_or_set("user_ns", "prefs", lambda: {"user": "A"}, user_id="userA")
    v_b = cache_get_or_set("user_ns", "prefs", lambda: {"user": "B"}, user_id="userB")
    assert v_a["user"] == "A" and v_b["user"] == "B"

    # Fail-open when Redis is unreachable / raises
    broken_redis = MagicMock()
    broken_redis.get.side_effect = ConnectionError("Redis down")
    broken_redis.setex.side_effect = ConnectionError("Redis down")
    with patch("app.core.cache._get_redis", return_value=broken_redis):
        res = cache_get_or_set("failopen_ns", "k2", lambda: {"ok": True}, ttl_seconds=30)
        assert res == {"ok": True}


def test_5_rate_limiting_burst_and_retry_after():
    rl_reset()
    # Direct sliding-window burst test
    for i in range(3):
        ok, retry = rl_check("burst-client", "/test", limit=3, window=30)
        assert ok is True and retry == 0
    ok, retry = rl_check("burst-client", "/test", limit=3, window=30)
    assert ok is False and retry >= 1

    # End-to-end middleware 429 + Retry-After on expensive endpoint (/api/v1/retrieval/search)
    rl_reset()
    orig_limit = settings.EXPENSIVE_RATE_LIMIT_PER_WINDOW
    settings.EXPENSIVE_RATE_LIMIT_PER_WINDOW = 2
    try:
        with TestClient(app) as c:
            uh = _login_headers(c, "user@financeai.demo", "User123!")
            r1 = c.get("/api/v1/retrieval/search?q=depense", headers=uh)
            r2 = c.get("/api/v1/retrieval/search?q=depense", headers=uh)
            r3 = c.get("/api/v1/retrieval/search?q=depense", headers=uh)
            assert r1.status_code == 200 and r2.status_code == 200
            assert r3.status_code == 429
            assert int(r3.headers["retry-after"]) >= 1
    finally:
        settings.EXPENSIVE_RATE_LIMIT_PER_WINDOW = orig_limit
        rl_reset()


def test_8_indexing_explain_and_no_n_plus_1():
    cache_clear_all()
    with TestClient(app) as c:
        ah = _login_headers(c, "admin@financeai.demo", "Admin123!")
        queries = []

        def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            queries.append(statement)

        event.listen(engine, "before_cursor_execute", before_cursor_execute)
        try:
            r = c.get("/api/v1/documents", headers=ah)
            assert r.status_code == 200
            assert len(r.json()) >= 5
        finally:
            event.remove(engine, "before_cursor_execute", before_cursor_execute)

        # Bounded query count: user lookup + session check + documents query + 1 aggregated chunk count query (NOT N per-doc chunk queries)
        chunk_queries = [q for q in queries if "document_chunks" in q.lower()]
        assert len(chunk_queries) == 1, f"Expected 1 aggregate chunk query, got {len(chunk_queries)}: {chunk_queries}"

    # Verify SQLite EXPLAIN QUERY PLAN uses indexes for hot paths
    with SessionLocal() as db:
        p1 = db.execute(text("EXPLAIN QUERY PLAN SELECT id FROM documents WHERE lifecycle_status='in_force' AND processing_status='ready'")).fetchall()
        p2 = db.execute(text("EXPLAIN QUERY PLAN SELECT id FROM document_chunks WHERE document_id='abc'")).fetchall()
        p3 = db.execute(text("EXPLAIN QUERY PLAN SELECT id FROM event_outbox WHERE processing_status='pending' ORDER BY created_at")).fetchall()
        assert any("idx_documents_lifecycle_proc" in str(r) for r in p1), p1
        assert any("idx_chunks_doc_idx" in str(r) for r in p2), p2
        assert any("idx_outbox_status_created" in str(r) for r in p3), p3


def test_9_acid_transaction_rollback_and_deadlock_retry():
    rl_reset()
    with TestClient(app, raise_server_exceptions=False) as c:
        uh = _login_headers(c, "user@financeai.demo", "User123!")
        with SessionLocal() as db:
            conv_before = db.query(Conversation).count()
            msg_before = db.query(Message).count()

        # Simulate mid-transaction failure during record_audit inside POST /api/v1/chat/completions
        with patch("app.api.routers.chat.record_audit", side_effect=RuntimeError("simulated mid-tx crash")):
            r = c.post("/api/v1/chat/completions", json={"question": "Test rollback atomicity"}, headers=uh)
            assert r.status_code == 500

        with SessionLocal() as db:
            assert db.query(Conversation).count() == conv_before, "Orphaned Conversation left behind after failure!"
            assert db.query(Message).count() == msg_before, "Partial Messages left behind after failure!"

    # Test deadlock retry helper
    from sqlalchemy.exc import OperationalError

    mock_db = MagicMock()
    mock_db.commit.side_effect = [OperationalError("stmt", {}, Exception("database is locked")), None]
    commit_with_retry(mock_db, max_attempts=3)
    assert mock_db.commit.call_count == 2


def test_14_and_16_outbox_eventual_consistency_dlq_and_dedupe():
    rl_reset()
    cache_clear_all()
    with TestClient(app) as c:
        ah = _login_headers(c, "admin@financeai.demo", "Admin123!")
        # Eventual consistency: async_ingest=true returns pending immediately, then worker converges to ready
        content = f"Async ingestion eventual consistency document {uuid.uuid4()}".encode()
        r = c.post(
            "/api/v1/documents?async_ingest=true",
            files={"file": ("async_test.txt", content, "text/plain")},
            headers=ah,
        )
        assert r.status_code == 200, r.text
        doc_id = r.json()["id"]
        assert r.json()["processing_status"] == "pending"
        st1 = c.get(f"/api/v1/documents/{doc_id}/ingestion-status", headers=ah)
        assert st1.json()["status"] == "pending"

        with SessionLocal() as db:
            processed = process_once(db)
            assert processed >= 1
        st2 = c.get(f"/api/v1/documents/{doc_id}/ingestion-status", headers=ah)
        assert st2.json()["status"] == "processed"

    # Poison message retries with exponential backoff -> DLQ routing + consumer deduplication
    with SessionLocal() as db:
        db.query(OutboxEvent).delete()
        db.commit()

        poison = OutboxEvent(event_id=f"poison-{uuid.uuid4()}", event_type="test.poison", max_retries=2)
        dedupe_id = f"dedupe-{uuid.uuid4()}"
        dup1 = OutboxEvent(event_id=dedupe_id, event_type="test.ok")
        dup2 = OutboxEvent(event_id=dedupe_id, event_type="test.ok")
        db.add_all([poison, dup1, dup2])
        db.commit()

        handled_ids = []

        def flaky_handler(_db, ev):
            if ev.event_type == "test.poison":
                raise ValueError("poison payload")
            handled_ids.append(ev.id)

        # First pass: dup1 processed once, dup2 skipped by event_id dedupe, poison scheduled for retry
        process_once(db, handler=flaky_handler)
        assert len(handled_ids) == 1
        db.refresh(poison)
        assert poison.processing_status == "pending" and poison.retry_count == 1
        assert poison.next_attempt_at is not None

        # Simulate backoff elapsed and retry -> hits max_retries=2 -> routed to dead_letter
        poison.next_attempt_at = poison.created_at
        db.commit()
        process_once(db, handler=flaky_handler)
        db.refresh(poison)
        assert poison.processing_status == "dead_letter" and poison.retry_count == 2


def test_17_idempotency_keys():
    rl_reset()
    cache_clear_all()
    with TestClient(app) as c:
        ah = _login_headers(c, "admin@financeai.demo", "Admin123!")
        uh = _login_headers(c, "user@financeai.demo", "User123!")
        key = f"idem-{uuid.uuid4()}"

        # Document upload idempotency: second identical call returns cached response (not 409)
        content = f"Idempotent upload test treasury {uuid.uuid4()}".encode()
        r1 = c.post(
            "/api/v1/documents",
            files={"file": ("idem.txt", content, "text/plain")},
            headers={**ah, "Idempotency-Key": key},
        )
        assert r1.status_code == 200, r1.text
        r2 = c.post(
            "/api/v1/documents",
            files={"file": ("idem.txt", content, "text/plain")},
            headers={**ah, "Idempotency-Key": key},
        )
        assert r2.status_code == 200
        assert r2.json()["id"] == r1.json()["id"]

        # Chat idempotency: produces only 1 conversation
        chat_key = f"chat-idem-{uuid.uuid4()}"
        with SessionLocal() as db:
            before = db.query(Conversation).count()
        c1 = c.post("/api/v1/chat/completions", json={"question": "Qu'est ce que l'engagement ?"}, headers={**uh, "Idempotency-Key": chat_key})
        c2 = c.post("/api/v1/chat/completions", json={"question": "Qu'est ce que l'engagement ?"}, headers={**uh, "Idempotency-Key": chat_key})
        assert c1.status_code == 200 and c2.status_code == 200
        assert c1.json()["conversation_id"] == c2.json()["conversation_id"]
        with SessionLocal() as db:
            assert db.query(Conversation).count() == before + 1


def test_19_circuit_breaker_open_half_open_and_fallback():
    breaker = CircuitBreaker("test_cb", failure_threshold=2, recovery_timeout=0.05)
    old_retries = settings.NVIDIA_MAX_RETRIES
    settings.NVIDIA_MAX_RETRIES = 0
    try:
        failing_post = MagicMock(side_effect=httpx.ConnectTimeout("timeout"))
        for _ in range(2):
            with pytest.raises(ServiceUnavailableError):
                resilient_post_json("https://example.test/api", {}, {}, breaker=breaker, post_fn=failing_post)
        assert breaker.state == "OPEN"
        calls_before = failing_post.call_count

        # Fast-fail while OPEN: zero outbound HTTP calls!
        with pytest.raises(ServiceUnavailableError, match="OPEN"):
            resilient_post_json("https://example.test/api", {}, {}, breaker=breaker, post_fn=failing_post)
        assert failing_post.call_count == calls_before

        # Wait for recovery_timeout -> HALF_OPEN -> success closes breaker
        time.sleep(0.07)
        assert breaker.state == "HALF_OPEN"
        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.headers = {}
        ok_resp.json.return_value = {"ok": True}
        ok_resp.raise_for_status = lambda: None
        out = resilient_post_json("https://example.test/api", {}, {}, breaker=breaker, post_fn=lambda *a, **kw: ok_resp)
        assert out == {"ok": True} and breaker.state == "CLOSED"

        # Verify provider-level fallback when llm_breaker / reranker_breaker are open
        llm_breaker.reset()
        reranker_breaker.reset()
        settings.NVIDIA_API_KEY = "test-key"
        llm_breaker._state = "OPEN"
        llm_breaker._opened_at = time.monotonic() + 100
        res = NvidiaLLMProvider().generate_structured([{"role": "user", "content": "q"}])
        assert res.abstained is True and "unavailable" in res.limitations[0]

        reranker_breaker._state = "OPEN"
        reranker_breaker._opened_at = time.monotonic() + 100
        base_docs = [{"id": "c1", "content": "a"}, {"id": "c2", "content": "b"}]
        assert NvidiaReranker().rerank("q", base_docs) == base_docs
    finally:
        settings.NVIDIA_MAX_RETRIES = old_retries
        llm_breaker.reset()
        reranker_breaker.reset()


def test_20_observability_json_logs_correlation_and_metrics():
    fmt = JsonLogFormatter()
    tok = request_id_var.set("corr-xyz-789")
    try:
        rec = logging.LogRecord("test", logging.INFO, __file__, 1, "Token was Bearer secret.jwt.token", (), None)
        rendered = fmt.format(rec)
        parsed = json.loads(rendered)
        assert parsed["request_id"] == "corr-xyz-789"
        assert "[REDACTED]" in parsed["msg"] and "secret.jwt.token" not in parsed["msg"]
    finally:
        request_id_var.reset(tok)

    # Verify X-Request-ID propagates to outbound HTTP headers
    tok = request_id_var.set("trace-out-456")
    try:
        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.headers = {}
        ok_resp.json.return_value = {"ok": True}
        ok_resp.raise_for_status = lambda: None
        post_spy = MagicMock(return_value=ok_resp)
        cb = CircuitBreaker("obs_cb")
        resilient_post_json("https://example.test/v1", {}, {}, breaker=cb, post_fn=post_spy)
        assert post_spy.call_args.kwargs["headers"]["X-Request-ID"] == "trace-out-456"
    finally:
        request_id_var.reset(tok)

    with TestClient(app) as c:
        ah = _login_headers(c, "admin@financeai.demo", "Admin123!")
        r = c.get("/health", headers={"X-Request-ID": "req-e2e-999"})
        assert r.headers["x-request-id"] == "req-e2e-999"
        m = c.get("/metrics", headers=ah)
        assert m.status_code == 200
        assert "financeai_http_requests_total" in m.text
        assert "financeai_cache_hits_total" in m.text
        assert "financeai_circuit_breaker_open" in m.text
