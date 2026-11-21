from app.core.config import settings
from app.core.resilience import ServiceUnavailableError, reranker_breaker, reranker_fallback
from app.providers.nvidia_base import auth_headers, post_with_retry


class NvidiaReranker:
    name = "nvidia"

    def __init__(self):
        self.url = settings.NVIDIA_RERANK_URL
        self.model = settings.NVIDIA_RERANK_MODEL

    def rerank(self, query, ranked):
        if not ranked:
            return ranked
        payload = {"model": self.model, "query": {"text": query}, "passages": [{"text": c["content"]} for c in ranked]}
        try:
            data = post_with_retry(self.url, payload, auth_headers(), breaker=reranker_breaker)
        except ServiceUnavailableError:
            return reranker_fallback(ranked)
        results = data.get("rankings") or data.get("results") or []
        by_index = {}
        for r in results:
            idx = r.get("index", r.get("passage_index"))
            score = r.get("logit", r.get("relevance_logit", r.get("score", 0)))
            if idx is not None:
                by_index[idx] = float(score)
        for i, c in enumerate(ranked):
            c["rerank_score"] = by_index.get(i, 0)
        return sorted(ranked, key=lambda c: -c["rerank_score"])
