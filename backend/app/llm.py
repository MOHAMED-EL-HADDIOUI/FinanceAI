"""LLM provider abstraction. none/mock work offline; openai-compatible/ollama need env config, never hardcoded keys."""
import json
import time

import httpx
from pydantic import BaseModel

from app.core.config import settings


class LLMResponse(BaseModel):
    answer: str
    language: str = "fr"
    cited_chunk_ids: list = []
    abstained: bool = False
    limitations: list = []
    usage: dict = {}

class NoneProvider:
    name="none"
    def generate(self,messages): raise RuntimeError("LLM_PROVIDER=none (extractive fallback)")
    def generate_structured(self,messages,schema=None): raise RuntimeError("LLM_PROVIDER=none")
    def get_model_info(self): return {"provider":"none","configured":False}
    def health_check(self): return {"ok":True,"mode":"extractive"}

class MockProvider:
    """Deterministic test provider: extracts answer sentences containing cited ids from user prompt context. Never invents ids."""
    name="mock"
    def generate(self,messages): return self.generate_structured(messages).answer
    def generate_structured(self,messages,schema=None):
        # messages: system + user containing [CHUNK id] evidences; mock picks first evidence verbatim
        user="\n".join(m.get("content","") for m in messages if m.get("role")=="user")
        import re
        m=re.search(r"\[CHUNK ([^\]]+)\].*?content:\s*(.+?)(?:\n\[CHUNK|\Z)", user, re.DOTALL)
        if not m: return LLMResponse(answer="",abstained=True,limitations=["mock: no evidence"])
        return LLMResponse(answer=m.group(2).strip()[:800], cited_chunk_ids=[m.group(1).strip()], usage={"prompt_tokens":len(user.split()),"completion_tokens":10})
    def get_model_info(self): return {"provider":"mock","configured":True,"model":"mock-deterministic"}
    def health_check(self): return {"ok":True}

class OpenAICompatibleProvider:
    name="openai_compatible"
    def __init__(self): self.base=settings.LLM_BASE_URL.rstrip("/"); self.key=settings.LLM_API_KEY; self.model=settings.LLM_MODEL; self.timeout=settings.LLM_TIMEOUT
    def _post(self,payload):
        if not self.base or not self.model: raise RuntimeError("LLM_BASE_URL/LLM_MODEL not configured")
        last=None
        for i in range(settings.LLM_MAX_RETRIES+1):
            try:
                r=httpx.post(self.base+"/chat/completions",json=payload,headers={"Authorization":f"Bearer {self.key}"} if self.key else {},timeout=self.timeout)
                r.raise_for_status(); return r.json()
            except Exception as e:
                last=e; time.sleep(0.1*(i+1))
        raise RuntimeError(f"LLM provider failed: {last}")
    def generate(self,messages): return self._post({"model":self.model,"messages":messages,"temperature":settings.LLM_TEMPERATURE})["choices"][0]["message"]["content"]
    def generate_structured(self,messages,schema=None):
        sys=list(messages)
        sys.append({"role":"system","content":'Respond ONLY with JSON matching {"answer":str,"language":str,"cited_chunk_ids":[str],"abstained":bool,"limitations":[str]}. cited_chunk_ids must be ids from retrieved context only.'})
        data=self._post({"model":self.model,"messages":sys,"temperature":settings.LLM_TEMPERATURE,"response_format":{"type":"json_object"}})
        content=data["choices"][0]["message"]["content"]
        try: parsed=json.loads(content)
        except Exception: return LLMResponse(answer="",abstained=True,limitations=["invalid structured LLM output"])
        parsed["usage"]=data.get("usage",{})
        return LLMResponse(**parsed)
    def get_model_info(self): return {"provider":self.name,"model":self.model,"base_url_configured":bool(self.base),"key_configured":bool(self.key)}
    def health_check(self):
        try: self._post({"model":self.model,"messages":[{"role":"user","content":"ping"}],"max_tokens":1}); return {"ok":True}
        except Exception as e: return {"ok":False,"error":str(e)[:200]}

class OllamaProvider(OpenAICompatibleProvider):
    """Native /api/generate (verified working for qwen3.5:2b; /v1/chat/completions timed out for vision model)."""
    name="ollama"
    def __init__(self):
        super().__init__(); self.root=(settings.LLM_BASE_URL or "http://localhost:11434").replace("/v1","").rstrip("/")
    def _gen(self,prompt):
        if not self.model: raise RuntimeError("LLM_MODEL not configured")
        last=None
        for i in range(settings.LLM_MAX_RETRIES+1):
            try:
                r=httpx.post(self.root+"/api/generate",json={"model":self.model,"prompt":prompt,"stream":False,"options":{"temperature":settings.LLM_TEMPERATURE}},timeout=self.timeout); r.raise_for_status(); return r.json()
            except Exception as e: last=e; time.sleep(0.5*(i+1))
        raise RuntimeError(f"Ollama failed: {last}")
    def generate(self,messages): return self._gen("\n".join(m.get("content","") for m in messages))["response"]
    def generate_structured(self,messages,schema=None):
        prompt="\n".join(m.get("content","") for m in messages)+'\nRespond ONLY JSON {"answer":str,"language":str,"cited_chunk_ids":[str],"abstained":bool,"limitations":[str]}'
        data=self._gen(prompt); content=data.get("response","")
        try:
            start=content.find("{"); end=content.rfind("}")+1; parsed=json.loads(content[start:end])
        except Exception: return LLMResponse(answer="",abstained=True,limitations=["invalid structured LLM output"])
        return LLMResponse(**parsed)
    def health_check(self):
        try: self._gen("ping"); return {"ok":True}
        except Exception as e: return {"ok":False,"error":str(e)[:200]}

def get_llm_provider():
    p=(settings.LLM_PROVIDER or "none").lower()
    if p=="nvidia":
        from app.providers.nvidia_llm import NvidiaLLMProvider; return NvidiaLLMProvider()
    if p=="none": return NoneProvider()
    if p=="mock": return MockProvider()
    if p=="ollama": return OllamaProvider()
    if p in ("openai","openai_compatible"): return OpenAICompatibleProvider()
    raise ValueError(f"Unknown LLM_PROVIDER {p}")
