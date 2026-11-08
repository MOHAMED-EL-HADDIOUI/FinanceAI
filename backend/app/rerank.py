from app.core.config import settings


class IdentityReranker:
    name="none"
    def rerank(self,query,ranked): return ranked
class CrossEncoderReranker:
    name="cross_encoder"
    def __init__(self,model=None): self.model_name=model or settings.RERANKER_MODEL; self._m=None
    def rerank(self,query,ranked):
        try:
            from sentence_transformers import CrossEncoder
        except ImportError: return ranked
        if self._m is None: self._m=CrossEncoder(self.model_name)
        scores=self._m.predict([(query,c["content"]) for c in ranked])
        for c,s in zip(ranked,scores, strict=False): c["rerank_score"]=float(s)
        return sorted(ranked,key=lambda c:-c.get("rerank_score",0))
def get_reranker():
    p=(settings.RERANKER_PROVIDER or "none").lower()
    if p=="nvidia":
        from app.providers.nvidia_reranker import NvidiaReranker; return NvidiaReranker()
    return CrossEncoderReranker() if p in ("cross_encoder","sentence_transformers") and settings.RERANKER_MODEL else IdentityReranker()
