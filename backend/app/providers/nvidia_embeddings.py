from app.core.config import settings
from app.providers.nvidia_base import auth_headers, post_with_retry


class NvidiaEmbeddingProvider:
    name="nvidia"
    def __init__(self): self.base=settings.NVIDIA_EMBEDDING_BASE_URL.rstrip("/"); self.model_name=settings.NVIDIA_EMBEDDING_MODEL; self._dim=None
    def embed_documents(self,texts,input_type="passage"):
        if any(t is None for t in texts): raise ValueError("None text")
        data=post_with_retry(self.base+"/embeddings",{"input":list(texts),"model":self.model_name,"input_type":input_type,"encoding_format":"float"},auth_headers())
        vecs=[d["embedding"] for d in sorted(data["data"],key=lambda x:x["index"])]
        if not vecs or any(len(v)==0 for v in vecs): raise RuntimeError("Invalid NVIDIA embedding response")
        if self._dim and len(vecs[0])!=self._dim: raise RuntimeError(f"Embedding dimension mismatch {len(vecs[0])} vs {self._dim}")
        self._dim=len(vecs[0])
        if settings.EMBEDDING_NORMALIZE:
            import math
            vecs=[[x/(math.sqrt(sum(y*y for y in v)) or 1) for x in v] for v in vecs]
        return vecs
    def embed_query(self,q): return self.embed_documents([q],input_type="query")[0]
    def embed_text(self,t): return self.embed_documents([t],input_type="passage")[0]
    def get_model_name(self): return self.model_name
    def get_embedding_dimension(self):
        if self._dim: return self._dim
        return self.embed_query("dimension probe").__len__()
    def get_provider_info(self): return {"provider":"nvidia","model":self.model_name,"key_configured":bool(settings.NVIDIA_API_KEY),"input_types":{"index":"passage","query":"query"}}
