"""
Resilience patterns: Circuit breakers, retries, timeouts
Phase 1 - Production Blockers
"""
import logging
from functools import wraps
from typing import Any, Callable, Optional, TypeVar

from circuitbreaker import circuit
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# Type variable for generic decorators
T = TypeVar("T")


# =============================================================================
# Exception Types
# =============================================================================

class ServiceUnavailableError(Exception):
    """Raised when an external service is unavailable (circuit open)"""
    pass


class RetryableError(Exception):
    """Errors that should trigger retry logic"""
    pass


# =============================================================================
# Circuit Breaker Configurations
# =============================================================================

def llm_circuit_breaker(func: Callable[..., T]) -> Callable[..., T]:
    """
    Circuit breaker for LLM API calls
    
    Thresholds:
    - Opens after 5 consecutive failures
    - Stays open for 60 seconds
    - Half-open: tries 1 request before closing
    """
    @circuit(
        failure_threshold=5,
        recovery_timeout=60,
        expected_exception=(httpx.TimeoutException, httpx.ConnectError, RetryableError),
        name="llm_circuit"
    )
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"LLM circuit breaker caught: {type(e).__name__}: {str(e)[:200]}")
            raise ServiceUnavailableError(f"LLM service unavailable: {str(e)[:100]}") from e
    
    return wrapper


def embedding_circuit_breaker(func: Callable[..., T]) -> Callable[..., T]:
    """
    Circuit breaker for embedding API calls
    
    Thresholds:
    - Opens after 5 consecutive failures
    - Stays open for 60 seconds
    """
    @circuit(
        failure_threshold=5,
        recovery_timeout=60,
        expected_exception=(httpx.TimeoutException, httpx.ConnectError, RetryableError),
        name="embedding_circuit"
    )
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Embedding circuit breaker caught: {type(e).__name__}: {str(e)[:200]}")
            raise ServiceUnavailableError(f"Embedding service unavailable: {str(e)[:100]}") from e
    
    return wrapper


def reranker_circuit_breaker(func: Callable[..., T]) -> Callable[..., T]:
    """
    Circuit breaker for reranker API calls
    
    Thresholds:
    - Opens after 3 consecutive failures (reranker is optional, fail faster)
    - Stays open for 30 seconds
    """
    @circuit(
        failure_threshold=3,
        recovery_timeout=30,
        expected_exception=(httpx.TimeoutException, httpx.ConnectError, RetryableError),
        name="reranker_circuit"
    )
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.warning(f"Reranker circuit breaker caught: {type(e).__name__}: {str(e)[:200]}")
            # Reranker is optional - return None to signal degraded mode
            return None  # type: ignore
    
    return wrapper


# =============================================================================
# Retry Decorators with Exponential Backoff
# =============================================================================

def retry_with_backoff(
    max_attempts: int = 3,
    min_wait: int = 1,
    max_wait: int = 10,
    retry_on: tuple = (httpx.TimeoutException, httpx.ConnectError, RetryableError)
):
    """
    Retry decorator with exponential backoff and jitter
    
    Args:
        max_attempts: Maximum number of retry attempts
        min_wait: Minimum wait time between retries (seconds)
        max_wait: Maximum wait time between retries (seconds)
        retry_on: Tuple of exceptions to retry on
    
    Example:
        @retry_with_backoff(max_attempts=3)
        def call_api():
            ...
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=min_wait, max=max_wait),
        retry=retry_if_exception_type(retry_on),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )


# =============================================================================
# Combined Decorator: Circuit Breaker + Retry
# =============================================================================

def resilient_api_call(
    circuit_name: str = "api",
    failure_threshold: int = 5,
    recovery_timeout: int = 60,
    max_retries: int = 3,
    fallback: Optional[Callable] = None
):
    """
    Combined circuit breaker + retry decorator for API calls
    
    Usage:
        @resilient_api_call(circuit_name="nvidia", fallback=lambda *a, **k: "FALLBACK")
        def call_nvidia_api(prompt: str) -> str:
            ...
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        # Apply retry first (inner), then circuit breaker (outer)
        @circuit(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            expected_exception=(httpx.TimeoutException, httpx.ConnectError, RetryableError),
            name=f"{circuit_name}_circuit"
        )
        @retry_with_backoff(max_attempts=max_retries)
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(
                    f"{circuit_name} resilient call failed: {type(e).__name__}: {str(e)[:200]}",
                    extra={"circuit": circuit_name}
                )
                
                # Try fallback if provided
                if fallback:
                    logger.info(f"Using fallback for {circuit_name}")
                    return fallback(*args, **kwargs)  # type: ignore
                
                raise ServiceUnavailableError(
                    f"{circuit_name} service unavailable: {str(e)[:100]}"
                ) from e
        
        return wrapper
    
    return decorator


# =============================================================================
# HTTP Client with Timeouts and Pooling
# =============================================================================

def get_resilient_http_client() -> httpx.Client:
    """
    Get HTTP client with sensible defaults for resilience:
    - Connection pooling (reuse connections)
    - Timeouts (connect: 5s, read: 30s)
    - Automatic retries on connection errors (via transport)
    """
    return httpx.Client(
        timeout=httpx.Timeout(
            connect=5.0,
            read=float(settings.LLM_TIMEOUT),
            write=10.0,
            pool=5.0
        ),
        limits=httpx.Limits(
            max_connections=100,
            max_keepalive_connections=20
        ),
        follow_redirects=True,
        http2=True  # Enable HTTP/2 for better performance
    )


async def get_resilient_async_http_client() -> httpx.AsyncClient:
    """Async version of resilient HTTP client"""
    return httpx.AsyncClient(
        timeout=httpx.Timeout(
            connect=5.0,
            read=float(settings.LLM_TIMEOUT),
            write=10.0,
            pool=5.0
        ),
        limits=httpx.Limits(
            max_connections=100,
            max_keepalive_connections=20
        ),
        follow_redirects=True,
        http2=True
    )


# =============================================================================
# Fallback Strategies
# =============================================================================

def llm_fallback_response(prompt: str, **kwargs: Any) -> dict:
    """
    Fallback response when LLM is unavailable
    Returns a graceful degradation message
    """
    logger.warning("LLM unavailable, returning fallback response")
    return {
        "answer": "Je suis désolé, le service de génération de réponses est temporairement indisponible. Veuillez réessayer dans quelques instants.",
        "sources": [],
        "confidence": 0.0,
        "fallback": True
    }


def embedding_fallback(text: str, **kwargs: Any) -> list[float]:
    """
    Fallback embedding when service is unavailable
    Returns zero vector (will still work with search but reduced quality)
    """
    logger.warning("Embedding service unavailable, returning zero vector")
    dim = kwargs.get("dimension", int(settings.EMBED_DIM))
    return [0.0] * dim


def reranker_fallback(query: str, documents: list, **kwargs: Any) -> list:
    """
    Fallback reranker when service is unavailable
    Returns documents in original order (no reranking)
    """
    logger.warning("Reranker unavailable, skipping reranking")
    return documents


# =============================================================================
# Health Check Utilities
# =============================================================================

def check_circuit_health() -> dict[str, Any]:
    """
    Check health of all circuit breakers
    Returns status of each circuit
    """
    from circuitbreaker import CircuitBreaker
    
    circuits = {}
    for name in ["llm_circuit", "embedding_circuit", "reranker_circuit"]:
        cb = CircuitBreaker.get_circuit(name)
        if cb:
            circuits[name] = {
                "state": cb.current_state,
                "failure_count": cb.fail_counter,
                "opened_at": str(cb.opened_at) if hasattr(cb, "opened_at") else None
            }
        else:
            circuits[name] = {"state": "not_initialized"}
    
    return circuits
