import random
import time

import httpx

from app.core.config import settings

RETRYABLE={408,429,500,502,503,504}
def post_with_retry(url, payload, headers, timeout=None):
    timeout=timeout or settings.NVIDIA_TIMEOUT; last=None
    for i in range(settings.NVIDIA_MAX_RETRIES+1):
        try:
            r=httpx.post(url,json=payload,headers=headers,timeout=timeout)
            if r.status_code in RETRYABLE and i<settings.NVIDIA_MAX_RETRIES:
                wait=float(r.headers.get("Retry-After",0) or 0) or (0.5*(2**i)+random.uniform(0,0.3))
                time.sleep(wait); continue
            r.raise_for_status(); return r.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (401,403,404): raise  # never retry auth
            last=e
            if e.response.status_code not in RETRYABLE: raise
        except Exception as e: last=e
        time.sleep(0.5*(i+1))
    raise RuntimeError(f"NVIDIA request failed: {last}")
def auth_headers():
    if not settings.NVIDIA_API_KEY: raise RuntimeError("NVIDIA_API_KEY not configured")
    return {"Authorization":f"Bearer {settings.NVIDIA_API_KEY}","Content-Type":"application/json"}
