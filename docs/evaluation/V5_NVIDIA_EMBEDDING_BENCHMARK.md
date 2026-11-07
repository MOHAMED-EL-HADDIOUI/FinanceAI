# RAG V2 Benchmark

{
  "dataset_version": "v3-synthetic-1.0",
  "embedding": {
    "provider": "nvidia",
    "model": "nvidia/nemotron-3.5-embed-1b",
    "key_configured": true,
    "input_types": {
      "index": "passage",
      "query": "query"
    }
  },
  "retrieval_mode": "hybrid",
  "configs": {
    "semantic": {
      "n_answerable": 36,
      "n_total": 50,
      "recall@5": 0.8889,
      "recall@10": 0.8889,
      "hit_rate@10": 0.9722,
      "mrr": 0.9444,
      "ndcg@10": 0.9483,
      "abstention_correctness": 1.0,
      "citation_precision": 0.9722,
      "latency_s": 84.315
    },
    "lexical": {
      "n_answerable": 36,
      "n_total": 50,
      "recall@5": 0.8889,
      "recall@10": 0.8889,
      "hit_rate@10": 0.9722,
      "mrr": 0.7167,
      "ndcg@10": 0.779,
      "abstention_correctness": 1.0,
      "citation_precision": 0.9722,
      "latency_s": 87.668
    },
    "hybrid": {
      "n_answerable": 36,
      "n_total": 50,
      "recall@5": 0.8889,
      "recall@10": 0.8889,
      "hit_rate@10": 0.9722,
      "mrr": 0.8796,
      "ndcg@10": 0.9012,
      "abstention_correctness": 1.0,
      "citation_precision": 0.9722,
      "latency_s": 71.659
    },
    "hybrid+rerank": {
      "n_answerable": 36,
      "n_total": 50,
      "recall@5": 0.8889,
      "recall@10": 0.8889,
      "hit_rate@10": 0.9722,
      "mrr": 0.9722,
      "ndcg@10": 0.97,
      "abstention_correctness": 1.0,
      "citation_precision": 0.9722,
      "latency_s": 173.102
    }
  }
}
