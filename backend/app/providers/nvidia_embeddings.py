import math

from app.core.config import settings
from app.core.resilience import embedding_breaker
from app.providers.nvidia_base import auth_headers, post_with_retry


def validate_embedding_vector(vec: list[float], expected_dim: int | None = None) -> list[float]:
    if not vec:
        raise RuntimeError("Invalid empty embedding vector")
    out: list[float] = []
    for v in vec:
        fv = float(v)
        if not math.isfinite(fv):
            raise RuntimeError("Non-finite embedding value encountered")
        out.append(fv)
    if expected_dim and len(out) != expected_dim:
        raise RuntimeError(f"Embedding dimension mismatch: expected {expected_dim}, got {len(out)}")
    return out


class NvidiaEmbeddingProvider:
    name = "nvidia"

    def __init__(self, expected_dim: int | None = None):
        self.base = settings.NVIDIA_EMBEDDING_BASE_URL.rstrip("/")
        self.model_name = settings.NVIDIA_EMBEDDING_MODEL
        self._expected_dim = expected_dim or (int(settings.EMBED_DIM) if settings.ENV == "production" else None)
        self._dim: int | None = None

    def embed_documents(self, texts, input_type="passage"):
        if any(t is None for t in texts):
            raise ValueError("None text")
        data = post_with_retry(
            self.base + "/embeddings",
            {"input": list(texts), "model": self.model_name, "input_type": input_type, "encoding_format": "float"},
            auth_headers(),
            breaker=embedding_breaker,
        )
        raw_items = data.get("data") if isinstance(data, dict) else None
        if not isinstance(raw_items, list) or not raw_items:
            raise RuntimeError("Invalid NVIDIA embedding response")
        vecs = [
            validate_embedding_vector(d["embedding"], expected_dim=self._expected_dim)
            for d in sorted(raw_items, key=lambda x: x["index"])
        ]
        if len(vecs) != len(texts):
            raise RuntimeError("Embedding response count mismatch")
        dim0 = len(vecs[0])
        if any(len(v) != dim0 for v in vecs):
            raise RuntimeError("Inconsistent embedding dimensions in batch")
        if self._dim and dim0 != self._dim:
            raise RuntimeError(f"Embedding dimension mismatch {dim0} vs {self._dim}")
        self._dim = dim0
        if settings.EMBEDDING_NORMALIZE:
            vecs = [[x / (math.sqrt(sum(y * y for y in v)) or 1.0) for x in v] for v in vecs]
        return vecs

    def embed_query(self, q):
        return self.embed_documents([q], input_type="query")[0]

    def embed_text(self, t):
        return self.embed_documents([t], input_type="passage")[0]

    def get_model_name(self):
        return self.model_name

    def get_embedding_dimension(self):
        return self._dim or int(settings.EMBED_DIM)

    def health_check(self):
        try:
            vec = self.embed_query("health probe")
            return {"ok": True, "model": self.model_name, "dimension": len(vec), "circuit": embedding_breaker.snapshot()}
        except Exception as e:
            return {"ok": False, "model": self.model_name, "error": str(e)[:200], "circuit": embedding_breaker.snapshot()}

    def get_provider_info(self):
        return {
            "provider": "nvidia",
            "model": self.model_name,
            "dimension": self.get_embedding_dimension(),
            "key_configured": bool(settings.NVIDIA_API_KEY),
            "input_types": {"index": "passage", "query": "query"},
            "circuit": embedding_breaker.snapshot(),
        }
