import json

from app.core.config import settings
from app.core.resilience import ServiceUnavailableError, llm_breaker, llm_fallback_response
from app.llm import LLMResponse
from app.providers.nvidia_base import auth_headers, post_with_retry


class NvidiaLLMProvider:
    name = "nvidia"

    def __init__(self):
        self.base = settings.NVIDIA_CHAT_BASE_URL.rstrip("/")
        self.model = settings.NVIDIA_CHAT_MODEL

    def generate(self, messages):
        data = post_with_retry(
            self.base + "/chat/completions",
            {"model": self.model, "messages": messages, "temperature": settings.LLM_TEMPERATURE},
            auth_headers(),
            breaker=llm_breaker,
        )
        return data["choices"][0]["message"]["content"]

    def generate_structured(self, messages, schema=None):
        msgs = list(messages)
        msgs.append(
            {
                "role": "system",
                "content": 'Respond ONLY JSON {"answer":str,"language":str,"cited_chunk_ids":[str],"abstained":bool,"limitations":[str]}. Only ids from evidence.',
            }
        )
        try:
            data = post_with_retry(
                self.base + "/chat/completions",
                {"model": self.model, "messages": msgs, "temperature": settings.LLM_TEMPERATURE},
                auth_headers(),
                breaker=llm_breaker,
            )
        except ServiceUnavailableError:
            return LLMResponse(**llm_fallback_response())
        content = data["choices"][0]["message"]["content"]
        try:
            parsed = json.loads(content[content.find("{") : content.rfind("}") + 1])
        except Exception:
            return LLMResponse(answer="", abstained=True, limitations=["invalid structured NVIDIA output"])
        if not isinstance(parsed, dict):
            return LLMResponse(answer="", abstained=True, limitations=["invalid structured NVIDIA output"])
        for list_field in ("limitations", "cited_chunk_ids"):
            val = parsed.get(list_field)
            if isinstance(val, str):
                parsed[list_field] = [] if val.strip().lower() in ("", "none", "n/a", "null") else [val.strip()]
            elif val is None and list_field in parsed:
                parsed[list_field] = []
        if isinstance(parsed.get("abstained"), str):
            parsed["abstained"] = parsed["abstained"].strip().lower() in ("true", "1", "yes")
        elif parsed.get("abstained") is None and "abstained" in parsed:
            parsed["abstained"] = False
        if parsed.get("answer") is None:
            parsed["answer"] = ""
        parsed["usage"] = data.get("usage", {})
        return LLMResponse(**parsed)

    def get_model_info(self):
        return {"provider": "nvidia", "model": self.model, "key_configured": bool(settings.NVIDIA_API_KEY)}

    def health_check(self):
        try:
            self.generate([{"role": "user", "content": "ping"}])
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)[:200]}
