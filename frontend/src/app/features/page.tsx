import { Card } from '@/components/ui';
import styles from './page.module.css';

const features = [
  {
    icon: "✓",
    title: "Evidence-grounded answers",
    description: "Every claim cites a real document and page. If evidence is insufficient, the platform explicitly abstains — it never invents chunk IDs, pages or article references."
  },
  {
    icon: "⚡",
    title: "Hybrid RAG retrieval",
    description: "Dense semantic vectors (NVIDIA Nemotron 2048-dim) + PostgreSQL full-text search (accent-insensitive), fused by Reciprocal Rank Fusion and optionally reranked by the NVIDIA cross-encoder reranker."
  },
  {
    icon: "🔍",
    title: "Layered answerability",
    description: "Language detection, domain/intent assessment, prompt-injection and historical-coverage checks, reranker evidence assessment, claim-to-evidence validation, then generation."
  },
  {
    icon: "🌍",
    title: "Multilingual by design",
    description: "French, Arabic (full RTL layout), English and Spanish — with confidence-aware language detection and per-language evaluation."
  },
  {
    icon: "🏛️",
    title: "Institutional governance",
    description: "Document lifecycle, reviewer assignment, source verification, temporal versioning (effective start/end), and a hash-chained audit trail you can verify."
  },
  {
    icon: "🔒",
    title: "Secure by default",
    description: "JWT with session binding and revocation, CSRF protection, RBAC (ADMIN / DOCUMENT_MANAGER / REVIEWER / USER), rate limiting, and fail-closed production gates."
  },
  {
    icon: "⚙️",
    title: "Operational depth",
    description: "Async ingestion jobs with retries and dead-letter handling, Prometheus metrics, transactional outbox, full backup/restore proof (497 KB dump, 0.9 s restore)."
  },
  {
    icon: "📊",
    title: "Measured honesty",
    description: "Published evaluation: 94.6% on 56 synthetic cases (not human ground truth), 100% on 11 curated hard cases — limitations documented, never hidden."
  },
];

export default function Features() {
  return (
    <main className={styles.container}>
      {/* Hero Section */}
      <div className={styles.hero}>
        <h1 className={styles.title}>Platform Features</h1>
        <p className={styles.subtitle}>
          Enterprise-grade financial document intelligence powered by NVIDIA infrastructure. 
          Activate each capability on the chat home page.
        </p>
      </div>

      {/* Features Grid */}
      <div className={styles.featuresGrid}>
        {features.map((feature, index) => (
          <Card key={index} variant="outlined" className={styles.featureCard}>
            <div className={styles.featureIcon}>{feature.icon}</div>
            <Card.Title className={styles.featureTitle}>{feature.title}</Card.Title>
            <Card.Description className={styles.featureDescription}>
              {feature.description}
            </Card.Description>
          </Card>
        ))}
      </div>

      {/* CTA Card */}
      <Card variant="elevated" className={styles.ctaCard}>
        <Card.Header>
          <Card.Title className={styles.ctaTitle}>Ready to try?</Card.Title>
        </Card.Header>
        <Card.Content>
          <p className={styles.ctaDescription}>
            Sign in on the home page, upload a PDF/TXT document from <strong>Documents</strong>, 
            and ask a question — answers will show their cited evidence and an abstention badge 
            when appropriate.
          </p>
          <div className={styles.ctaActions}>
            <a href="/" className={styles.ctaButton}>Get Started</a>
            <a href="/documents" className={styles.ctaButtonSecondary}>View Documents</a>
          </div>
        </Card.Content>
      </Card>
    </main>
  );
}
