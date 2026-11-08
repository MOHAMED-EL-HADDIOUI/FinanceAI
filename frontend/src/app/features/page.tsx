const F = [
  ["Evidence-grounded answers", "Every claim cites a real document and page. If evidence is insufficient, the platform explicitly abstains — it never invents chunk IDs, pages or article references."],
  ["Hybrid RAG retrieval", "Dense semantic vectors (NVIDIA Nemotron 2048-dim) + PostgreSQL full-text search (accent-insensitive), fused by Reciprocal Rank Fusion and optionally reranked by the NVIDIA cross-encoder reranker."],
  ["Layered answerability", "Language detection, domain/intent assessment, prompt-injection and historical-coverage checks, reranker evidence assessment, claim-to-evidence validation, then generation."],
  ["Multilingual by design", "French, Arabic (full RTL layout), English and Spanish — with confidence-aware language detection and per-language evaluation."],
  ["Institutional governance", "Document lifecycle, reviewer assignment, source verification, temporal versioning (effective start/end), and a hash-chained audit trail you can verify."],
  ["Secure by default", "JWT with session binding and revocation, CSRF protection, RBAC (ADMIN / DOCUMENT_MANAGER / REVIEWER / USER), rate limiting, and fail-closed production gates."],
  ["Operational depth", "Async ingestion jobs with retries and dead-letter handling, Prometheus metrics, transactional outbox, full backup/restore proof (497 KB dump, 0.9 s restore)."],
  ["Measured honesty", "Published evaluation: 94.6% on 56 synthetic cases (not human ground truth), 100% on 11 curated hard cases — limitations documented, never hidden."],
];
export default function Features() {
  return (<main>
    <h1>Features</h1>
    <p style={{ color: "var(--muted)" }}>You can activate each capability on the chat home page. Highlights:</p>
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))", gap: 14, marginTop: 16 }}>
      {F.map(([t, d], i) => <section className="card" key={i}><h2 style={{ fontSize: 17 }}>{t}</h2><p style={{ color: "var(--muted)" }}>{d}</p></section>)}
    </div>
    <section className="card" style={{ marginTop: 18 }}>
      <h2>Try it</h2>
      <p>Sign in on the home page, upload a PDF/TXT document from <strong>Documents</strong>, and ask a question — answers will show their cited evidence and an abstention badge when appropriate.</p>
    </section>
  </main>);
}
