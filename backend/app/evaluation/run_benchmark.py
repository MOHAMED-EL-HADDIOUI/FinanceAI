"""Benchmark runner: python -m app.evaluation.run_benchmark (run from backend/, needs DB seeded or will report)."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
from app.core.config import settings
from app.embeddings import embedding_info
from app.evaluation.dataset import DATASET_VERSION, QUESTIONS
from app.evaluation.metrics import run_retrieval_eval


def main():
    try:
        from app.main import SessionLocal, all_chunks
        from app.services import retrieve
        with SessionLocal() as db:
            chunks=all_chunks(db)
            if not chunks: print(json.dumps({"error":"no chunks in DB; start app to seed"})); return
            configs={}
            for mode in ("semantic","lexical","hybrid"):
                t0=time.time(); configs[mode]=run_retrieval_eval(QUESTIONS, lambda q,top_k=10,m=mode: retrieve(q,chunks,top_k=top_k,mode=m)); configs[mode]["latency_s"]=round(time.time()-t0,3)
            t0=time.time(); configs["hybrid+rerank"] = run_retrieval_eval(QUESTIONS, lambda q,top_k=10: retrieve(q,chunks,top_k=top_k,mode="hybrid",rerank=True)); configs["hybrid+rerank"]["latency_s"]=round(time.time()-t0,3)
            report={"dataset_version":DATASET_VERSION,"embedding":embedding_info(),"retrieval_mode":settings.RETRIEVAL_MODE,"configs":configs}
            print(json.dumps(report,ensure_ascii=False,indent=2))
            os.makedirs("../docs/evaluation",exist_ok=True)
            open("../docs/evaluation/RAG_V2_REPORT.md","w",encoding="utf-8").write("# RAG V2 Benchmark\n\n"+json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    except Exception as e:
        print(json.dumps({"error":str(e),"note":"benchmark could not run in this environment"}))
if __name__=="__main__": main()
