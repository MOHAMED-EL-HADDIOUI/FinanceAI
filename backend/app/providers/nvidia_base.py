import httpx

from app.core.config import settings
from app.core.resilience import CircuitBreaker, ServiceUnavailableError, llm_breaker, resilient_post_json


def post_with_retry(
    url: str,
    payload: dict,
    headers: dict,
    timeout: float | None = None,
    breaker: CircuitBreaker | None = None,
):
    try:
        return resilient_post_json(
            url,
            payload,
            headers,
            breaker=breaker or llm_breaker,
            timeout=timeout,
            post_fn=lambda u, **kw: httpx.post(u, **kw),
        )
    except ServiceUnavailableError:
        raise
    except Exception as exc:
        raise RuntimeError(f"NVIDIA request failed: {exc}") from exc


def auth_headers():
    if not settings.NVIDIA_API_KEY:
        raise RuntimeError("NVIDIA_API_KEY not configured")
    return {"Authorization": f"Bearer {settings.NVIDIA_API_KEY}", "Content-Type": "application/json"}
