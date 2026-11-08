"""Embedding provider abstraction. Hash = deterministic test-only baseline. SentenceTransformers = real multilingual (lazy import, downloads model once, cached)."""
import hashlib
import math
import re
from functools import lru_cache

from app.core.config import settings


def _normalize(v):
    n=math.sqrt(sum(x*x for x in v)) or 1.0
    return [round(x/n,6) for x in v]

class HashEmbeddingProvider:
    name="hash"; model_name="hash-384-v1"; dimension=384
    def embed_documents(self,texts): return [self.embed_text(t) for t in texts]
    def embed_query(self,q): return self.embed_text(q)
    def embed_text(self,text):
        if text is None: raise ValueError("text is None")
        vec=[0.0]*self.dimension
        for t in re.findall(r'\w+', (text or "").lower()):
            h=int(hashlib.md5(t.encode()).hexdigest()[:8],16)  # noqa: S324 - test-only deterministic token hashing, not security/password use
            vec[h%self.dimension]+=1.0; vec[(h//self.dimension)%self.dimension]+=0.5
        return _normalize(vec)
    def get_model_name(self): return self.model_name
    def get_embedding_dimension(self): return self.dimension
    def get_provider_info(self): return {"provider":self.name,"model":self.model_name,"dimension":self.dimension,"normalized":True,"test_only":True}

class SentenceTransformerEmbeddingProvider:
    name="sentence_transformers"
    def __init__(self, model_name=None, device=None):
        self.model_name=model_name or settings.EMBEDDING_MODEL
        self.device=device or settings.EMBEDDING_DEVICE
        self._model=None
    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as e:
                raise RuntimeError("sentence-transformers not installed: pip install sentence-transformers") from e
            self._model=SentenceTransformer(self.model_name, device=None if self.device=="auto" else self.device)
        return self._model
    def embed_documents(self,texts):
        if any(t is None for t in texts): raise ValueError("None text")
        vecs=self._load().encode(list(texts), batch_size=settings.EMBEDDING_BATCH_SIZE, normalize_embeddings=settings.EMBEDDING_NORMALIZE, show_progress_bar=False)
        return [list(map(float,v)) for v in vecs]
    def embed_query(self,q): return self.embed_documents([q])[0]
    def embed_text(self,t): return self.embed_query(t)
    def get_model_name(self): return self.model_name
    def get_embedding_dimension(self):
        try: return int(self._load().get_sentence_embedding_dimension())
        except Exception: return 1024  # bge-m3
    def get_provider_info(self): return {"provider":self.name,"model":self.model_name,"dimension":self.get_embedding_dimension(),"device":self.device,"normalized":settings.EMBEDDING_NORMALIZE}

@lru_cache(maxsize=1)
def get_embedding_provider():
    p=(settings.EMBEDDING_PROVIDER or "hash").lower()
    if p=="nvidia":
        from app.providers.nvidia_embeddings import NvidiaEmbeddingProvider; return NvidiaEmbeddingProvider()
    if p in ("sentence_transformers","st","bge-m3"): return SentenceTransformerEmbeddingProvider()
    if p=="hash": return HashEmbeddingProvider()
    raise ValueError(f"Unknown EMBEDDING_PROVIDER {p}")

def embed(text): return get_embedding_provider().embed_text(text)
def embed_documents(texts): return get_embedding_provider().embed_documents(texts)
def embedding_info():
    try: return get_embedding_provider().get_provider_info()
    except Exception as e: return {"provider":settings.EMBEDDING_PROVIDER,"model":settings.EMBEDDING_MODEL,"error":str(e)}
