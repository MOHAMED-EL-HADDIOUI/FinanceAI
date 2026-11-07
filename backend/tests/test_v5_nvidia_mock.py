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

def test_nvidia_embedding_query_passage_types():
    with patch("app.providers.nvidia_base.httpx.post",return_value=fake_resp({"data":[{"index":0,"embedding":[0.1,0.2]}]})) as m:
        os.environ["NVIDIA_API_KEY"]="test-key"
        from app.core.config import settings; settings.NVIDIA_API_KEY="test-key"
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
    from app.providers.nvidia_llm import NvidiaLLMProvider; assert NvidiaLLMProvider().generate([{"role":"user","content":"ping"}])
