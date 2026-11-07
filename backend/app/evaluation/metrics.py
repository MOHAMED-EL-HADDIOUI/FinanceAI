import math
def _relevant(ranked, q):
    rel=[]
    for i,r in enumerate(ranked,1):
        title=(r.get("document_title") or "").lower(); content=r.get("content","").lower()
        kw=q.get("expected_keywords",[]); tc=q.get("expected_title_contains","").lower()
        hit=(tc in title if tc else False) or any(k.lower() in content for k in kw)
        if hit: rel.append(i)
    return rel
def recall_at_k(ranked,q,k):
    rel=_relevant(ranked,q)
    if not q.get("answerable"): return None
    total=max(len(q.get("expected_keywords",[])),1)
    # keyword-based relevant count capped
    hits=len([i for i in rel if i<=k])
    return min(hits/total,1.0) if hits else 0.0
def hit_rate_at_k(ranked,q,k): rel=_relevant(ranked,q); return 1.0 if any(i<=k for i in rel) else 0.0
def mrr(ranked,q):
    rel=_relevant(ranked,q); return 1.0/rel[0] if rel else 0.0
def ndcg_at_k(ranked,q,k=10):
    rel=_relevant(ranked,q); relset=set(rel)
    dcg=sum(1/math.log2(i+1) for i in rel if i<=k)
    ideal=sum(1/math.log2(i+1) for i in range(1,min(len(rel),k)+1))
    return dcg/ideal if ideal else 0.0
def run_retrieval_eval(questions, retrieve_fn, top_k=10):
    ans=[q for q in questions if q.get("answerable")]
    res={"n_answerable":len(ans),"n_total":len(questions),"recall@5":0,"recall@10":0,"hit_rate@10":0,"mrr":0,"ndcg@10":0}
    if not ans: return res
    for q in ans:
        r=retrieve_fn(q["question"], top_k=top_k)
        res["recall@5"]+=recall_at_k(r,q,5); res["recall@10"]+=recall_at_k(r,q,10); res["hit_rate@10"]+=hit_rate_at_k(r,q,10); res["mrr"]+=mrr(r,q); res["ndcg@10"]+=ndcg_at_k(r,q,10)
    n=len(ans)
    for k in res:
        if k not in ("n_answerable","n_total"): res[k]=round(res[k]/n,4)
    # abstention correctness on unanswerable: relevance below threshold proxy = no relevant in top5
    un=[q for q in questions if not q.get("answerable")]
    correct=sum(1 for q in un if not _relevant(retrieve_fn(q["question"],top_k=5),q))
    res["abstention_correctness"]=round(correct/len(un),4) if un else 1.0
    res["citation_precision"]=res["hit_rate@10"]  # retrieved top evidence relevant
    return res
