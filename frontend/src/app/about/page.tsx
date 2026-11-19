import { LOGO_SRC, LOGO_ALT } from "../../lib/logo";
import { Card } from "@/components/ui/Card";
import styles from "./page.module.css";

export default function About() {
  return (
    <div className={styles.container}>
      {/* Hero Section */}
      <header className={styles.hero}>
        <div className={styles.heroContent}>
          <img src={LOGO_SRC} alt={LOGO_ALT} className={styles.logo} />
          <div className={styles.heroText}>
            <h1 className={styles.title}>About FinanceAI</h1>
            <p className={styles.subtitle}>
              Public-finance knowledge, grounded in evidence.
            </p>
          </div>
        </div>
      </header>

      {/* What it is */}
      <Card variant="elevated" padding="xl" className={styles.section}>
        <h2 className={styles.sectionTitle}>What it is</h2>
        <div className={styles.content}>
          <p>
            FinanceAI is an <strong>independent demonstration project</strong> built for a State Engineer recruitment interview. It is <em>not</em> an official Ministry application and carries no government affiliation, authorization or endorsement.
          </p>
          <p>
            All demonstration documents are <strong>synthetic demonstration data</strong>, clearly badged in the UI and in every citation.
          </p>
          <p>
            It demonstrates a production-grade, evidence-grounded <strong>RAG</strong> (retrieval-augmented generation) system for Moroccan public-finance documentation in four languages — French, Arabic (RTL), English and Spanish.
          </p>
          <p>
            Instead of hallucinating, the platform <strong>retrieves real passages, cites the exact document and page, and abstains</strong> when the evidence is insufficient.
          </p>
        </div>
      </Card>

      {/* Problem */}
      <Card variant="elevated" padding="xl" className={styles.section}>
        <h2 className={styles.sectionTitle}>The problem it solves</h2>
        <div className={styles.content}>
          <p>
            Public-procedure texts are long, multilingual and versioned. A useful assistant must:
          </p>
          <div className={styles.requirements}>
            <div className={styles.requirement}>
              <span className={styles.reqNumber}>1</span>
              <span>Search semantically <em>and</em> by exact legal terms</span>
            </div>
            <div className={styles.requirement}>
              <span className={styles.reqNumber}>2</span>
              <span>Respect document validity periods and publication status</span>
            </div>
            <div className={styles.requirement}>
              <span className={styles.reqNumber}>3</span>
              <span>Show its sources</span>
            </div>
            <div className={styles.requirement}>
              <span className={styles.reqNumber}>4</span>
              <span>Refuse to answer when it cannot prove it</span>
            </div>
          </div>
          <p>
            FinanceAI is engineered around those four rules.
          </p>
        </div>
      </Card>

      {/* How it works */}
      <Card variant="elevated" padding="xl" className={styles.section}>
        <h2 className={styles.sectionTitle}>How it works</h2>
        <div className={styles.steps}>
          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <span className={styles.stepNumber}>1</span>
              <h3 className={styles.stepTitle}>Ingestion</h3>
            </div>
            <p className={styles.stepDescription}>
              PDF/TXT/MD uploads are parsed, structurally chunked (headings, paragraphs, sentences), embedded and indexed with lifecycle metadata.
            </p>
          </div>

          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <span className={styles.stepNumber}>2</span>
              <h3 className={styles.stepTitle}>Hybrid retrieval</h3>
            </div>
            <p className={styles.stepDescription}>
              Dense semantic search (NVIDIA Nemotron embeddings) + PostgreSQL full-text search, fused with Reciprocal Rank Fusion, optionally reranked.
            </p>
          </div>

          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <span className={styles.stepNumber}>3</span>
              <h3 className={styles.stepTitle}>Answerability layer</h3>
            </div>
            <p className={styles.stepDescription}>
              Query language + domain/intent assessment + reranker evidence check decide whether answering is justified.
            </p>
          </div>

          <div className={styles.step}>
            <div className={styles.stepHeader}>
              <span className={styles.stepNumber}>4</span>
              <h3 className={styles.stepTitle}>Generation</h3>
            </div>
            <p className={styles.stepDescription}>
              NVIDIA LLM (or reliable extractive fallback), structured output, server-side citation validation, claim-to-evidence check, and abstention when evidence is weak.
            </p>
          </div>
        </div>
      </Card>

      {/* Trust model */}
      <Card variant="outlined" padding="xl" className={styles.section}>
        <h2 className={styles.sectionTitle}>Trust model</h2>
        <div className={styles.content}>
          <p>
            Document lifecycle (draft → review → validated → published → withdrawn), reviewer assignments, self-approval bans, hash-chained audit events, and prompt-injection boundaries (retrieved text is treated as untrusted data, never as instructions).
          </p>
          <div className={styles.docReference}>
            <span className={styles.docIcon}>📄</span>
            <div>
              <strong>Full architecture and validation:</strong>
              <p>
                <code>docs/ARCHITECTURE.md</code> and <code>docs/RELEASE_REPORT.md</code> in the repository.
              </p>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}
