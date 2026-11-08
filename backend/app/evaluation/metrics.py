"""Retrieval + generation metrics. Relevance is keyword-based PROXY until human labels land; see dataset.py."""
import math
from collections import defaultdict


def _relevant(ranked, q):
    rel = []
    for i, r in enumerate(ranked, 1):
        title = (r.get("document_title") or "").lower(); content = r.get("content", "").lower()
        kw = q.get("expected_keywords", []) or []
        tc = (q.get("expected_title_contains") or "").lower()
        # Preferred: explicit expected ids (when human labels exist)
        exp_ids = set(q.get("expected_chunk_ids", []) or []) | set(q.get("expected_document_ids", []) or q.get("expected_doc_ids", []) or [])
        hit = False
        if exp_ids:
            hit = (r.get("id") in exp_ids) or (r.get("document_id") in exp_ids)
        else:
            hit = (tc in title if tc else False) or any(k.lower() in content for k in kw)
        if hit:
            rel.append(i)
    return rel

def recall_at_k(ranked, q, k):
    if not q.get("answerable"):
        return None
    rel = _relevant(ranked, q)
    exp = q.get("expected_chunk_ids") or q.get("expected_document_ids") or q.get("expected_keywords") or []
    total = max(len(exp), 1)
    hits = len([i for i in rel if i <= k])
    return min(hits / total, 1.0) if hits else 0.0

def precision_at_k(ranked, q, k):
    rel = _relevant(ranked, q)
    return len([i for i in rel if i <= k]) / k if k else 0.0

def hit_rate_at_k(ranked, q, k):
    rel = _relevant(ranked, q); return 1.0 if any(i <= k for i in rel) else 0.0

def mrr(ranked, q):
    rel = _relevant(ranked, q); return 1.0 / rel[0] if rel else 0.0

def ndcg_at_k(ranked, q, k=10):
    rel = _relevant(ranked, q)
    dcg = sum(1 / math.log2(i + 1) for i in rel if i <= k)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0

def citation_precision(cited, relevant_ids):
    if not cited: return 1.0
    return len(set(cited) & set(relevant_ids)) / len(cited)

def citation_recall(cited, relevant_ids):
    if not relevant_ids: return 1.0
    return len(set(cited) & set(relevant_ids)) / len(relevant_ids)

def faithfulness(answer, quoted_texts):
    if not answer: return 0.0
    at = set(answer.lower().split()); et = set(" ".join(quoted_texts).lower().split())
    return len(at & et) / len(at) if at else 0.0

def run_retrieval_eval(questions, retrieve_fn, top_k=10):
    ans = [q for q in questions if q.get("answerable")]
    by_lang = defaultdict(list)
    res = {"n_answerable": len(ans), "n_total": len(questions), "recall@5": 0, "recall@10": 0, "precision@10": 0, "hit_rate@10": 0, "mrr": 0, "ndcg@10": 0}
    for q in ans:
        r = retrieve_fn(q["question"], top_k=top_k)
        res["recall@5"] += recall_at_k(r, q, 5); res["recall@10"] += recall_at_k(r, q, 10)
        res["precision@10"] += precision_at_k(r, q, 10)
        res["hit_rate@10"] += hit_rate_at_k(r, q, 10); res["mrr"] += mrr(r, q); res["ndcg@10"] += ndcg_at_k(r, q, 10)
        by_lang[q.get("language", "fr")].append(hit_rate_at_k(r, q, 10))
    n = len(ans) or 1
    for k in list(res):
        if k not in ("n_answerable", "n_total"):
            res[k] = round(res[k] / n, 4)
    un = [q for q in questions if not q.get("answerable")]
    correct = sum(1 for q in un if not _relevant(retrieve_fn(q["question"], top_k=5), q))
    res["abstention_precision"] = round(correct / len(un), 4) if un else 1.0
    res["abstention_correctness"] = res["abstention_precision"]  # backward-compat alias
    res["abstention_recall_proxy"] = res["abstention_precision"]
    res["hit_rate_by_language"] = {lang: round(sum(v) / len(v), 4) for lang, v in by_lang.items()}
    # citation metrics require explicit predicted vs expected ids — left for generation eval; not aliased to hit rate
    res["note"] = "keyword/id proxy relevance; human labels pending"
    return res
