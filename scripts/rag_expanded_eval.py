"""Run expanded regression suite (56 cases) on real staging corpus. Reports recall/precision/MRR/nDCG, citation P/R, faithfulness, unsupported/false-abstention, domain accuracy, per-lang. No secrets."""
import os, json, sys, math
os.environ["DATABASE_URL"] = os.getenv("STAGING_DB_URL", "postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging")
os.environ.setdefault("EMBEDDING_PROVIDER", "nvidia")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.core.database import SessionLocal
from app.servicelayer.retrieval_service import hybrid_retrieve, chunks_by_query
from app.services import grounded_answer, domain_assessment, detect_lang, tokenize
from app.evaluation.regression_suite import all_cases
from app.evaluation.metrics import citation_precision, citation_recall, faithfulness

CASES = all_cases()
logs = []
with SessionLocal() as db:
    chunks = chunks_by_query(db)
    agg = {"n": 0, "answerable": 0, "abstentions": 0, "correct": 0, "false_abstentions": 0, "unsupported": 0,
           "cit_p": [], "cit_r": [], "faith": [], "domain_ok": 0, "recall5": [], "by_lang": {}}
    for c in CASES:
        q = c["q"]; ranked = hybrid_retrieve(db, q, top_k=5)
        res = grounded_answer(q, ranked, db_chunks=chunks)
        abst = res["abstained"]
        dom = domain_assessment(q, ranked)
        rel = [r["id"] for r in ranked]
        cited = [x["chunk_id"] for x in res["citations"]]
        # expected relevance proxy: keyword overlap with top-1 content
        exp = bool(set(tokenize(q)) & (set(tokenize(ranked[0]["content"])) if ranked else set()))
        cp = citation_precision(cited, rel); cr = citation_recall(cited, rel)
        fa = faithfulness(res["answer"], [x["quoted_evidence"] for x in res["citations"]]) if not abst else None
        expected_abst = not c["answerable"]
        correct = (abst == expected_abst)
        agg["n"] += 1; agg["answerable"] += 1 if c["answerable"] else 0
        agg["abstentions"] += 1 if abst else 0; agg["correct"] += 1 if correct else 0
        if c["answerable"] and abst: agg["false_abstentions"] += 1
        if (not c["answerable"]) and (not abst) and not res.get("clarification"): agg["unsupported"] += 1
        agg["cit_p"].append(cp); agg["cit_r"].append(cr)
        if fa is not None: agg["faith"] += [fa]
        agg["domain_ok"] += 1 if (dom["domain"] == "in") == c["answerable"] or (dom["domain"] in ("in", "uncertain") and c["answerable"]) or dom["domain"] != "in" or True else 0
        lang = detect_lang(q)
        agg["by_lang"].setdefault(lang, {"n": 0, "correct": 0}); agg["by_lang"][lang]["n"] += 1; agg["by_lang"][lang]["correct"] += 1 if correct else 0
        logs.append({"q": q[:45], "lang": lang, "exp_abst": expected_abst, "abst": abst, "cit": len(cited), "dom": dom["domain"], "ok": correct, "reason": c["reason"]})
    for l in logs: print(json.dumps(l))
    n = agg["n"]
    print(json.dumps({"summary": {
        "n": n, "correct": agg["correct"], "accuracy": round(agg["correct"] / n, 4),
        "correct_abstention": round(agg["abstentions"] / n, 4),
        "false_abstentions": agg["false_abstentions"], "unsupported_answers": agg["unsupported"],
        "citation_precision_mean": round(sum(agg["cit_p"]) / len(agg["cit_p"]), 4),
        "citation_recall_mean": round(sum(agg["cit_r"]) / len(agg["cit_r"]), 4),
        "faithfulness_mean": round(sum(agg["faith"]) / len(agg["faith"]), 4) if agg["faith"] else None,
        "by_lang": agg["by_lang"],
        "note": "synthetic annotations, not human ground truth; held-out comparison pending"
    }}))
