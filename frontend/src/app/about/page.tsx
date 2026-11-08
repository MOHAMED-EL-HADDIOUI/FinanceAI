import { LOGO_SRC, LOGO_ALT } from "../../lib/logo";

export default function About() {
  return (<main>
    <header style={{ display: "flex", gap: 14, alignItems: "center" }}>
      <img src={LOGO_SRC} alt={LOGO_ALT} width={52} height={52} style={{ borderRadius: 10 }} />
      <div><h1 style={{ margin: 0 }}>About FinanceAI</h1>
      <p style={{ color: "var(--muted)", margin: 0 }}>Public-finance knowledge, grounded in evidence.</p></div>
    </header>
    <section className="card" style={{ marginTop: 20 }}>
      <h2>What it is</h2>
      <p>FinanceAI is an <strong>independent demonstration project</strong> built for a State Engineer recruitment interview. It is <em>not</em> an official Ministry application and carries no government affiliation, authorization or endorsement. All demonstration documents are <strong>synthetic demonstration data</strong>, clearly badged in the UI and in every citation.</p>
      <p>It demonstrates a production-grade, evidence-grounded **RAG** (retrieval-augmented generation) system for Moroccan public-finance documentation in four languages — French, Arabic (RTL), English and Spanish. Instead of hallucinating, the platform **retrieves real passages, cites the exact document and page, and abstains** when the evidence is insufficient.</p>
    </section>
    <section className="card" style={{ marginTop: 16 }}>
      <h2>The problem it solves</h2>
      <p>Public-procedure texts are long, multilingual and versioned. A useful assistant must (1) search semantically *and* by exact legal terms, (2) respect document validity periods and publication status, (3) show its sources, and (4) refuse to answer when it cannot prove it. FinanceAI is engineered around those four rules.</p>
    </section>
    <section className="card" style={{ marginTop: 16 }}>
      <h2>How it works</h2>
      <ol>
        <li><strong>Ingestion</strong> — PDF/TXT/MD uploads are parsed, structurally chunked (headings, paragraphs, sentences), embedded and indexed with lifecycle metadata.</li>
        <li><strong>Hybrid retrieval</strong> — dense semantic search (NVIDIA Nemotron embeddings) + PostgreSQL full-text search, fused with Reciprocal Rank Fusion, optionally reranked.</li>
        <li><strong>Answerability layer</strong> — query language + domain/intent assessment + reranker evidence check decide whether answering is justified.</li>
        <li><strong>Generation</strong> — NVIDIA LLM (or reliable extractive fallback), structured output, server-side citation validation, claim-to-evidence check, and abstention when evidence is weak.</li>
      </ol>
    </section>
    <section className="card" style={{ marginTop: 16 }}>
      <h2>Trust model</h2>
      <p>Document lifecycle (draft → review → validated → published → withdrawn), reviewer assignments, self-approval bans, hash-chained audit events, and prompt-injection boundaries (retrieved text is treated as untrusted data, never as instructions).</p>
      <p style={{ fontSize: 13, color: "var(--muted)" }}>Full architecture and validation: `docs/ARCHITECTURE.md` and `docs/RELEASE_REPORT.md` in the repository.</p>
    </section>
  </main>);
}
