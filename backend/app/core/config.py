import os
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError: pass
from pydantic_settings import BaseSettings
class Settings(BaseSettings):
    ENV: str = os.getenv("ENV","development")
    DATABASE_URL: str = os.getenv("DATABASE_URL","sqlite:///./financeai.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY","dev-only-change-me")
    EMBED_DIM: int = int(os.getenv("EMBED_DIM","384"))
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER","hash")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL","BAAI/bge-m3")
    EMBEDDING_DEVICE: str = os.getenv("EMBEDDING_DEVICE","auto")
    EMBEDDING_BATCH_SIZE: int = int(os.getenv("EMBEDDING_BATCH_SIZE","16"))
    EMBEDDING_NORMALIZE: bool = os.getenv("EMBEDDING_NORMALIZE","true").lower()=="true"
    TOP_K: int = int(os.getenv("TOP_K","5"))
    ABSTAIN_THRESHOLD: float = float(os.getenv("ABSTAIN_THRESHOLD","0.15"))
    RETRIEVAL_MODE: str = os.getenv("RETRIEVAL_MODE","hybrid")
    SEMANTIC_WEIGHT: float = float(os.getenv("SEMANTIC_WEIGHT","1.0"))
    LEXICAL_WEIGHT: float = float(os.getenv("LEXICAL_WEIGHT","1.0"))
    RRF_K: int = int(os.getenv("RRF_K","60"))
    CANDIDATE_K: int = int(os.getenv("CANDIDATE_K","20"))
    RERANKER_PROVIDER: str = os.getenv("RERANKER_PROVIDER","none")
    RERANKER_MODEL: str = os.getenv("RERANKER_MODEL","")
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER","none")
    LLM_MODEL: str = os.getenv("LLM_MODEL","")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY","")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL","")
    LLM_TIMEOUT: float = float(os.getenv("LLM_TIMEOUT","30"))
    LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES","2"))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE","0"))
    NVIDIA_API_KEY: str = os.getenv("NVIDIA_API_KEY","")
    NVIDIA_CHAT_BASE_URL: str = os.getenv("NVIDIA_CHAT_BASE_URL","https://integrate.api.nvidia.com/v1")
    NVIDIA_CHAT_MODEL: str = os.getenv("NVIDIA_CHAT_MODEL","nvidia/nemotron-3.5-bolt-e4b")
    NVIDIA_EMBEDDING_BASE_URL: str = os.getenv("NVIDIA_EMBEDDING_BASE_URL","https://integrate.api.nvidia.com/v1")
    NVIDIA_EMBEDDING_MODEL: str = os.getenv("NVIDIA_EMBEDDING_MODEL","nvidia/nemotron-3.5-embed-1b")
    NVIDIA_RERANK_URL: str = os.getenv("NVIDIA_RERANK_URL","https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-8b/reranking")
    NVIDIA_RERANK_MODEL: str = os.getenv("NVIDIA_RERANK_MODEL","nvidia/nemotron-3.5-rerank-8b")
    NVIDIA_TIMEOUT: float = float(os.getenv("NVIDIA_TIMEOUT","60"))
    NVIDIA_MAX_RETRIES: int = int(os.getenv("NVIDIA_MAX_RETRIES","2"))
    NVIDIA_MAX_CONCURRENT_REQUESTS: int = int(os.getenv("NVIDIA_MAX_CONCURRENT_REQUESTS","4"))
    SUPABASE_URL: str = os.getenv("SUPABASE_URL","")
    SUPABASE_PUBLISHABLE_KEY: str = os.getenv("SUPABASE_PUBLISHABLE_KEY","")
    SUPABASE_SECRET_KEY: str = os.getenv("SUPABASE_SECRET_KEY","")
    SUPABASE_JWKS_URL: str = os.getenv("SUPABASE_JWKS_URL","")
    KEYCLOAK_ISSUER: str = os.getenv("KEYCLOAK_ISSUER","")
def validate_production():
    issues=[]
    if settings.ENV=="production":
        if len(settings.SECRET_KEY)<32: issues.append("SECRET_KEY must be >=32 chars in production")
        if settings.DATABASE_URL.startswith("sqlite"): issues.append("SQLite not allowed in production")
        if not settings.NVIDIA_API_KEY: issues.append("NVIDIA_API_KEY required in production")
    return issues
settings = Settings()
