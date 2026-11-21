import os

try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError: pass
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ENV: str = os.getenv("ENV","development")
    DATABASE_URL: str = os.getenv("DATABASE_URL","sqlite:///./financeai.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY","dev-only-change-me")
    JWT_ISSUER: str = os.getenv("JWT_ISSUER","financeai")
    JWT_AUDIENCE: str = os.getenv("JWT_AUDIENCE","financeai")
    ACCESS_TOKEN_MINUTES: int = int(os.getenv("ACCESS_TOKEN_MINUTES","30"))
    REFRESH_TTL_DAYS: int = int(os.getenv("REFRESH_TTL_DAYS","7"))
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS","http://localhost:3000")
    REDIS_URL: str = os.getenv("REDIS_URL","")
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED","true").lower()=="true"
    RATE_LIMIT_PER_WINDOW: int = int(os.getenv("RATE_LIMIT_PER_WINDOW","200"))
    RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS","60"))
    AUTH_LOGIN_RATE_LIMIT: int = int(os.getenv("AUTH_LOGIN_RATE_LIMIT","10"))
    AUTH_SENSITIVE_RATE_LIMIT: int = int(os.getenv("AUTH_SENSITIVE_RATE_LIMIT","5"))
    AUTH_REFRESH_RATE_LIMIT: int = int(os.getenv("AUTH_REFRESH_RATE_LIMIT","30"))
    EXPENSIVE_RATE_LIMIT_PER_WINDOW: int = int(os.getenv("EXPENSIVE_RATE_LIMIT_PER_WINDOW","60"))
    EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS","60"))
    TRUSTED_PROXY_CIDRS: str = os.getenv("TRUSTED_PROXY_CIDRS","127.0.0.1/32,::1/128,172.16.0.0/12,10.0.0.0/8,192.168.0.0/16")
    METRICS_SCRAPE_TOKEN: str = os.getenv("METRICS_SCRAPE_TOKEN","")
    LOCKOUT_THRESHOLD: int = int(os.getenv("LOCKOUT_THRESHOLD","5"))
    LOCKOUT_MINUTES: int = int(os.getenv("LOCKOUT_MINUTES","15"))
    SEED_DEMO: bool = os.getenv("SEED_DEMO","true").lower()=="true"
    EMBED_DIM: int = int(os.getenv("EMBED_DIM","384"))
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER","hash")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL","BAAI/bge-m3")
    EMBEDDING_DEVICE: str = os.getenv("EMBEDDING_DEVICE","auto")
    EMBEDDING_BATCH_SIZE: int = int(os.getenv("EMBEDDING_BATCH_SIZE","16"))
    EMBEDDING_NORMALIZE: bool = os.getenv("EMBEDDING_NORMALIZE","true").lower()=="true"
    EMBEDDING_FALLBACK_PROVIDER: str = os.getenv("EMBEDDING_FALLBACK_PROVIDER","")
    TOP_K: int = int(os.getenv("TOP_K","5"))
    ABSTAIN_THRESHOLD: float = float(os.getenv("ABSTAIN_THRESHOLD","0.30"))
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
    NVIDIA_EMBEDDING_MODEL: str = os.getenv("NVIDIA_EMBEDDING_MODEL","nvidia/nemotron-3-embed-1b")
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
        if len(settings.SECRET_KEY.encode("utf-8"))<32 or settings.SECRET_KEY=="dev-only-change-me": issues.append("SECRET_KEY must be >=32 bytes in production")
        if settings.DATABASE_URL.startswith("sqlite"): issues.append("SQLite not allowed in production")
        if settings.EMBEDDING_PROVIDER=="hash": issues.append("Hash embeddings not allowed in production")
        if settings.LLM_PROVIDER=="none": issues.append("Disabled LLM provider not allowed in production")
        if not settings.NVIDIA_API_KEY and settings.EMBEDDING_PROVIDER=="nvidia": issues.append("NVIDIA_API_KEY required in production")
        if settings.SEED_DEMO: issues.append("SEED_DEMO must be false in production")
        if settings.METRICS_SCRAPE_TOKEN and len(settings.METRICS_SCRAPE_TOKEN.encode("utf-8"))<32: issues.append("METRICS_SCRAPE_TOKEN must be >=32 bytes in production")
        for o in (s.strip() for s in settings.CORS_ORIGINS.split(",") if s.strip()):
            if o == "*":
                issues.append("Wildcard CORS not allowed in production")
            elif o.startswith("http://"):
                issues.append(f"Insecure HTTP origin '{o}' not allowed in production (HTTPS required)")
    return issues
settings = Settings()
