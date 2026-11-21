import os,sys,json
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
import pytest, httpx
from unittest.mock import patch, MagicMock
from app.providers.nvidia_embeddings import NvidiaEmbeddingProvider
from app.providers.nvidia_llm import NvidiaLLMProvider
from app.providers.nvidia_reranker import NvidiaReranker

def fake_resp(data,status=200):
    r=MagicMock(); r.json.return_value=data; r.status_code=status; r.headers={}; r.raise_for_status=lambda: None if status<400 else (_ for _ in ()).throw(httpx.HTTPStatusError("err",request=MagicMock(),response=r))
    return r

def test_nvidia_embedding_query_passage_types(monkeypatch):
    with patch("app.providers.nvidia_base.httpx.post",return_value=fake_resp({"data":[{"index":0,"embedding":[0.1,0.2]}]})) as m:
        monkeypatch.setenv("NVIDIA_API_KEY","test-key")
        from app.core.config import settings; monkeypatch.setattr(settings,"NVIDIA_API_KEY","test-key")
        p=NvidiaEmbeddingProvider(); v=p.embed_query("q?"); assert len(v)==2 and v[0]>0
        payload=m.call_args.kwargs["json"]; assert payload["input_type"]=="query"
        v2=p.embed_documents(["doc"]); assert m.call_args.kwargs["json"]["input_type"]=="passage"

def test_nvidia_embedding_invalid_dimension():
    with patch("app.providers.nvidia_base.httpx.post",return_value=fake_resp({"data":[{"index":0,"embedding":[]}]})):
        from app.core.config import settings; settings.NVIDIA_API_KEY="k"
        with pytest.raises(RuntimeError): NvidiaEmbeddingProvider().embed_query("x")

def test_nvidia_llm_structured():
    with patch("app.providers.nvidia_base.httpx.post",return_value=fake_resp({"choices":[{"message":{"content":json.dumps({"answer":"a","language":"fr","cited_chunk_ids":["id1"],"abstained":False,"limitations":[]})}}],"usage":{"total_tokens":5}})):
        from app.core.config import settings; settings.NVIDIA_API_KEY="k"
        r=NvidiaLLMProvider().generate_structured([{"role":"user","content":"q"}]); assert r.answer=="a" and r.usage["total_tokens"]==5

def test_nvidia_llm_invalid_json_abstains():
    with patch("app.providers.nvidia_base.httpx.post",return_value=fake_resp({"choices":[{"message":{"content":"not json"}}]})):
        from app.core.config import settings; settings.NVIDIA_API_KEY="k"
        r=NvidiaLLMProvider().generate_structured([{"role":"user","content":"q"}]); assert r.abstained==True

def test_nvidia_rerank_orders():
    with patch("app.providers.nvidia_base.httpx.post",return_value=fake_resp({"rankings":[{"index":1,"relevance_logit":2.0},{"index":0,"relevance_logit":0.5}]})):
        from app.core.config import settings; settings.NVIDIA_API_KEY="k"
        ranked=[{"id":"a","content":"x"},{"id":"b","content":"y"}]; out=NvidiaReranker().rerank("q",ranked); assert out[0]["id"]=="b"

def test_nvidia_no_key():
    from app.core.config import settings; old=settings.NVIDIA_API_KEY; settings.NVIDIA_API_KEY=""
    try:
        with pytest.raises(RuntimeError): NvidiaEmbeddingProvider().embed_query("x")
    finally: settings.NVIDIA_API_KEY=old

def test_nvidia_live_skipped_by_default():
    if os.environ.get("NVIDIA_LIVE_TESTS")!="true": pytest.skip("live tests disabled (NVIDIA_LIVE_TESTS!=true)")
    from app.core.config import settings; settings.NVIDIA_API_KEY=os.environ["NVIDIA_API_KEY"]
    from app.providers.nvidia_llm import NvidiaLLMProvider
    from app.providers.nvidia_embeddings import NvidiaEmbeddingProvider
    from app.providers.nvidia_reranker import NvidiaReranker

    # 1. Live NVIDIA LLM chat + structured JSON citation check
    llm = NvidiaLLMProvider()
    ping_out = llm.generate([{"role": "user", "content": "Reply with one word: ok"}])
    assert ping_out and len(ping_out.strip()) > 0
    struct = llm.generate_structured([{"role": "user", "content": "Evidence [id=chunk-1]: Public expenditure has 4 stages: engagement, liquidation, ordonnancement, paiement. Question: What are the stages?"}])
    assert struct.answer and struct.abstained is False

    # 2. Live NVIDIA embedding (passage & query, 2048 dims)
    emb = NvidiaEmbeddingProvider()
    vecs = emb.embed_documents(["Exécution de la dépense publique : engagement, liquidation, ordonnancement, paiement."])
    qvec = emb.embed_query("étapes de la dépense publique")
    assert len(vecs) == 1 and len(vecs[0]) == len(qvec) == 2048

    # 3. Live NVIDIA reranker ordering
    rr = NvidiaReranker()
    ranked = [
        {"id": "c-unrelated", "content": "Weather forecast in Paris is rainy."},
        {"id": "c-target", "content": "L'exécution de la dépense publique comprend l'engagement, la liquidation, l'ordonnancement et le paiement."},
    ]
    out = rr.rerank("étapes de la dépense publique", ranked)
    assert out[0]["id"] == "c-target"


def test_nvidia_structured_coerces_string_limitations_and_citations(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "NVIDIA_API_KEY", "test-key")
    payload = {
        "choices": [
            {
                "message": {
                    "content": '{"answer":"ok","language":"fr","cited_chunk_ids":"c1","abstained":"false","limitations":"none"}'
                }
            }
        ],
        "usage": {"total_tokens": 12},
    }
    with patch("app.providers.nvidia_base.httpx.post", return_value=fake_resp(payload)):
        out = NvidiaLLMProvider().generate_structured([{"role": "user", "content": "q"}])
    assert out.answer == "ok"
    assert out.cited_chunk_ids == ["c1"]
    assert out.limitations == []
    assert out.abstained is False


def test_nvidia_resilience_http_200_429_500_502_503_and_permanent_4xx(monkeypatch):
    import time as _time

    from app.core.config import settings
    from app.core.resilience import CircuitBreaker, ServiceUnavailableError, resilient_post_json

    orig_sleep = _time.sleep
    monkeypatch.setattr(settings, "NVIDIA_MAX_RETRIES", 2)
    monkeypatch.setattr("app.core.resilience.time.sleep", lambda *_: None)

    # 200 OK succeeds cleanly
    brk = CircuitBreaker("test_emb", failure_threshold=2, recovery_timeout=0.05)
    calls = {"n": 0}

    def ok_post(*a, **kw):
        calls["n"] += 1
        return fake_resp({"data": [{"index": 0, "embedding": [0.5, 0.5]}]}, status=200)

    res = resilient_post_json("https://example.test/v1/embeddings", {}, {}, breaker=brk, post_fn=ok_post)
    assert res["data"][0]["embedding"] == [0.5, 0.5] and calls["n"] == 1 and brk.state == "CLOSED"

    # 429 (with Retry-After) then 200 succeeds after bounded retry
    seq_429 = [fake_resp({}, status=429), fake_resp({"ok": True}, status=200)]
    seq_429[0].headers = {"Retry-After": "0.01"}
    idx = {"i": 0}

    def post_429(*a, **kw):
        r = seq_429[idx["i"]]
        idx["i"] += 1
        return r

    res = resilient_post_json("https://example.test/v1/embeddings", {}, {}, breaker=brk, post_fn=post_429)
    assert res == {"ok": True} and idx["i"] == 2 and brk.state == "CLOSED"

    # Permanent 400/401 must NOT retry and must NOT trip the circuit breaker
    perm_calls = {"n": 0}

    def post_401(*a, **kw):
        perm_calls["n"] += 1
        return fake_resp({"error": "invalid api key"}, status=401)

    with pytest.raises(httpx.HTTPStatusError):
        resilient_post_json("https://example.test/v1/embeddings", {}, {}, breaker=brk, post_fn=post_401)
    assert perm_calls["n"] == 1 and brk.state == "CLOSED"

    # Transient 500 -> 502 -> 503 exhausts retries, records failure, and 2nd outage trips circuit OPEN -> HALF_OPEN -> CLOSED
    for status_seq in ([500, 502, 503], [503, 503, 503]):
        it = iter(status_seq)
        with pytest.raises(ServiceUnavailableError):
            resilient_post_json(
                "https://example.test/v1/embeddings",
                {},
                {},
                breaker=brk,
                post_fn=lambda *a, **kw: fake_resp({}, status=next(it)),
            )
    assert brk.state == "OPEN"
    # Fast-fail while OPEN (0 upstream calls made)
    open_calls = {"n": 0}
    with pytest.raises(ServiceUnavailableError):
        resilient_post_json(
            "https://example.test/v1/embeddings",
            {},
            {},
            breaker=brk,
            post_fn=lambda *a, **kw: open_calls.__setitem__("n", open_calls["n"] + 1) or fake_resp({}, status=200),
        )
    assert open_calls["n"] == 0

    # Wait recovery_timeout -> HALF_OPEN probe recovers back to CLOSED
    orig_sleep(0.06)
    res = resilient_post_json(
        "https://example.test/v1/embeddings",
        {},
        {},
        breaker=brk,
        post_fn=lambda *a, **kw: fake_resp({"recovered": True}, status=200),
    )
    assert res == {"recovered": True} and brk.state == "CLOSED"


def test_nvidia_timeout_and_dimension_validation_and_compatibility(monkeypatch):
    from app.core.config import settings
    from app.core.resilience import ServiceUnavailableError, embedding_breaker
    from app.services import retrieve

    embedding_breaker.reset()
    monkeypatch.setattr(settings, "NVIDIA_API_KEY", "test-key")
    monkeypatch.setattr(settings, "NVIDIA_MAX_RETRIES", 1)
    monkeypatch.setattr("app.core.resilience.time.sleep", lambda *_: None)

    try:
        # Connect timeout -> raises ServiceUnavailableError cleanly
        with patch("app.providers.nvidia_base.httpx.post", side_effect=httpx.ConnectTimeout("timeout")):
            with pytest.raises(ServiceUnavailableError):
                NvidiaEmbeddingProvider().embed_query("q")
    finally:
        embedding_breaker.reset()

    # Wrong embedding dimension enforced before returning
    monkeypatch.setattr(settings, "EMBED_DIM", 2048)
    with patch(
        "app.providers.nvidia_base.httpx.post",
        return_value=fake_resp({"data": [{"index": 0, "embedding": [0.1, 0.2]}]}),
    ):
        with pytest.raises(RuntimeError, match="dimension mismatch"):
            NvidiaEmbeddingProvider(expected_dim=2048).embed_query("q")

    # Incompatible embedding_model chunks are never mixed into retrieval results
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "hash")
    from app.embeddings import get_embedding_provider

    get_embedding_provider.cache_clear()
    try:
        incompatible_chunks = [
            {
                "id": "stale-1",
                "document_id": "d1",
                "content": "depense publique tresorerie",
                "embedding": [0.1] * 2048,
                "embedding_model": "nvidia/nemotron-3.5-embed-1b",
                "category": "Dépenses publiques",
                "language": "fr",
            }
        ]
        assert retrieve("depense publique", incompatible_chunks, mode="semantic") == []
    finally:
        get_embedding_provider.cache_clear()
