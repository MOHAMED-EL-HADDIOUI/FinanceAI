import json

from app.core.config import settings
from app.llm import LLMResponse
from app.providers.nvidia_base import auth_headers, post_with_retry


class NvidiaLLMProvider:
    name="nvidia"
    def __init__(self): self.base=settings.NVIDIA_CHAT_BASE_URL.rstrip("/"); self.model=settings.NVIDIA_CHAT_MODEL
    def generate(self,messages):
        data=post_with_retry(self.base+"/chat/completions",{"model":self.model,"messages":messages,"temperature":settings.LLM_TEMPERATURE},auth_headers())
        return data["choices"][0]["message"]["content"]
    def generate_structured(self,messages,schema=None):
        msgs=list(messages); msgs.append({"role":"system","content":'Respond ONLY JSON {"answer":str,"language":str,"cited_chunk_ids":[str],"abstained":bool,"limitations":[str]}. Only ids from evidence.'})
        data=post_with_retry(self.base+"/chat/completions",{"model":self.model,"messages":msgs,"temperature":settings.LLM_TEMPERATURE},auth_headers())
        content=data["choices"][0]["message"]["content"]
        try:
            parsed=json.loads(content[content.find("{"):content.rfind("}")+1])
        except Exception: return LLMResponse(answer="",abstained=True,limitations=["invalid structured NVIDIA output"])
        parsed["usage"]=data.get("usage",{})
        return LLMResponse(**parsed)
    def get_model_info(self): return {"provider":"nvidia","model":self.model,"key_configured":bool(settings.NVIDIA_API_KEY)}
    def health_check(self):
        try: self.generate([{"role":"user","content":"ping"}]); return {"ok":True}
        except Exception as e: return {"ok":False,"error":str(e)[:200]}
