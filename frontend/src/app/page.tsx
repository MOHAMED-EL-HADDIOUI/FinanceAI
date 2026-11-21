"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { API, IS_DEMO_BUILD } from "../lib/config";
import { t, dirFor, type Locale } from "../i18n/dict";
import { useLocale } from "../hooks/useLang";
import { LOGO_SRC, LOGO_ALT } from "../lib/logo";
import { VoiceInput } from "../components/VoiceInput";
import { SuggestedQuestions } from "../components/SuggestedQuestions";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import styles from "./page.module.css";

const EXAMPLES: Record<Locale, string[]> = {
  fr: ["Quelles sont les étapes de la dépense publique ?", "ما هي مهام الخزينة العامة للمملكة؟", "What are the stages of public expenditure?", "¿Cuáles son las etapas del gasto público?"],
  ar: ["ما هي مهام الخزينة العامة للمملكة؟", "Quelles sont les étapes de la dépense publique ?", "What are the stages of public expenditure?"],
  en: ["What are the stages of public expenditure?", "Quelles sont les étapes de la dépense publique ?", "ما هي مهام الخزينة العامة للمملكة؟"],
  es: ["¿Cuáles son las etapas del gasto público?", "Quelles sont les étapes de la dépense publique ?", "What are the stages of public expenditure?"],
};

export default function Home() {
  const { locale, change } = useLocale();
  const [q, setQ] = useState(""); const [out, setOut] = useState<any>(null);
  const [token, setToken] = useState(""); const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false); const [error, setError] = useState("");
  const [mode, setMode] = useState("hybrid"); const [llmMode, setLlmMode] = useState("extractive"); const [rerank, setRerank] = useState(false);
  const [copied, setCopied] = useState(false);
  const [history, setHistory] = useState<any[]>([]); const [uploadState, setUploadState] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [suggestions, setSuggestions] = useState<string[]>([]);

  async function loadHistory(tok: string) {
    try { const r = await fetch(API + "/api/v1/conversations", { headers: { Authorization: "Bearer " + tok } }); if (r.ok) setHistory(await r.json()); } catch {}
  }
  
  async function loadSuggestions() {
    if (!token) return;
    try {
      const r = await fetch(API + `/api/suggestions?language=${locale}&limit=6`, { headers: { Authorization: "Bearer " + token } });
      if (r.ok) {
        const data = await r.json();
        setSuggestions(data.suggestions || []);
      }
    } catch {}
  }

  useEffect(() => {
    if (token && !out) loadSuggestions();
  }, [token, out, locale]);
  async function doUpload() {
    if (!file || !token) return; setUploadState("…");
    const fd = new FormData(); fd.append("file", file);
    try {
      const r = await fetch(API + "/api/v1/documents", { method: "POST", headers: { Authorization: "Bearer " + token }, body: fd });
      const j = await r.json(); setUploadState(j.processing_status || j.detail || ("status " + r.status));
    } catch (e: any) { setUploadState(e.message); }
  }

  async function doLogin() {
    if (!email || !password) { setError(t(locale, "login") + ": " + "email + password required"); return; }
    try {
      const r = await fetch(API + "/api/v1/auth/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }), credentials: "include" });
      if (!r.ok) throw new Error("Login failed");
      const tok = (await r.json()).access_token; setToken(tok); setError(""); await loadHistory(tok);
    } catch (e: any) { setError(e.message); }
  }
  async function ask(question?: string) {
    const query = question || q; if (!query.trim() || !token) return; setLoading(true); setError("");
    try {
      const r = await fetch(API + "/api/v1/chat/completions", { method: "POST", headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" }, body: JSON.stringify({ question: query, retrieval_mode: mode, llm_mode: llmMode === "llm" ? "llm" : undefined, rerank }) });
      if (!r.ok) throw new Error("Request failed " + r.status); setOut(await r.json());
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }
  function copyAnswer() { if (out?.answer) { navigator.clipboard.writeText(out.answer); setCopied(true); setTimeout(() => setCopied(false), 1500); } }

  return (
    <div dir={dirFor(locale)} className={styles.container}>
      {/* Language Selector */}
      <div className={styles.languageSelector}>
        <label htmlFor="lang-select">{t(locale, "language")}</label>
        <select 
          id="lang-select"
          aria-label={t(locale, "language")} 
          value={locale} 
          onChange={e => change(e.target.value as Locale)}
        >
          <option value="fr">Français</option>
          <option value="ar">العربية</option>
          <option value="en">English</option>
          <option value="es">Español</option>
        </select>
      </div>

      {/* Hero Section */}
      <header className={styles.hero}>
        <div className={styles.heroContent}>
          <div className={styles.logoWrapper}>
            <img src={LOGO_SRC} alt={LOGO_ALT} className={styles.logo} />
            <h1 className={styles.heroTitle}>{t(locale, "chatTitle")}</h1>
          </div>
          <p className={styles.heroTagline}>{t(locale, "tagline")}</p>
          {IS_DEMO_BUILD && (
            <span className={styles.demoBadge}>
              {t(locale, "demoBadge")}
            </span>
          )}
        </div>
      </header>

      {/* Login Section */}
      {!token ? (
        <div className={styles.loginSection}>
          <Card variant="elevated" padding="lg">
            <Card.Header>
              <Card.Title>Sign In</Card.Title>
              <Card.Description>Access your FinanceAI account</Card.Description>
            </Card.Header>
            <Card.Content>
              <form onSubmit={(e) => { e.preventDefault(); doLogin(); }}>
                <div className={styles.formGroup}>
                  <Input
                    id="email"
                    type="email"
                    label="Email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                    required
                  />
                </div>
                <div className={styles.formGroup}>
                  <Input
                    id="pw"
                    type="password"
                    label={locale === "fr" ? "Mot de passe" : "Password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    autoComplete="current-password"
                    required
                  />
                </div>
                <Button 
                  type="submit" 
                  variant="primary" 
                  size="lg" 
                  fullWidth
                  disabled={!email || !password}
                >
                  {t(locale, "login")}
                </Button>
                {IS_DEMO_BUILD && (
                  <div className={styles.demoHint}>
                    💡 Demo build: prefill via env-supported demo accounts in docs.
                  </div>
                )}
              </form>
            </Card.Content>
          </Card>
          {error && (
            <div className={styles.errorMessage} role="alert">
              {error}
            </div>
          )}
        </div>
      ) : (
        <>
          {/* Settings Section */}
          <Card variant="outlined" padding="md">
            <Card.Header>
              <Card.Title>Query Settings</Card.Title>
              <Card.Description>Configure retrieval and generation modes</Card.Description>
            </Card.Header>
            <Card.Content>
              <div className={styles.settingsGrid}>
                <div className={styles.settingItem}>
                  <label htmlFor="retrieval-mode">{t(locale, "retrieval")}</label>
                  <select 
                    id="retrieval-mode"
                    value={mode} 
                    onChange={e => setMode(e.target.value)} 
                    aria-label={t(locale, "retrieval")}
                  >
                    <option value="hybrid">Hybrid</option>
                    <option value="semantic">Semantic</option>
                    <option value="lexical">Lexical</option>
                  </select>
                </div>
                <div className={styles.settingItem}>
                  <label htmlFor="llm-mode">{t(locale, "generation")}</label>
                  <select 
                    id="llm-mode"
                    value={llmMode} 
                    onChange={e => setLlmMode(e.target.value)} 
                    aria-label={t(locale, "generation")}
                  >
                    <option value="extractive">{t(locale, "extractive")}</option>
                    <option value="llm">{t(locale, "llm")}</option>
                  </select>
                </div>
                <div className={styles.settingItem}>
                  <label className={styles.checkboxLabel}>
                    <input 
                      type="checkbox" 
                      checked={rerank} 
                      onChange={e => setRerank(e.target.checked)} 
                    />
                    {t(locale, "rerank")}
                  </label>
                </div>
              </div>
            </Card.Content>
          </Card>

          {/* Query Section */}
          <div className={styles.querySection}>
            <Card variant="elevated" padding="lg">
              <form onSubmit={e => { e.preventDefault(); ask(); }} className={styles.queryForm}>
                <div className={styles.inputGroup}>
                  <div className={styles.inputWrapper}>
                    <Input
                      id="q"
                      label={t(locale, "question")}
                      value={q}
                      onChange={e => setQ(e.target.value)}
                      placeholder="Posez votre question / اسأل سؤالك"
                      disabled={!token}
                      autoFocus
                    />
                  </div>
                  <VoiceInput 
                    onTranscript={(text) => setQ(text)} 
                    language={locale === "ar" ? "ar-MA" : locale === "es" ? "es-ES" : locale === "en" ? "en-US" : "fr-FR"}
                    disabled={!token}
                  />
                </div>
                <Button 
                  type="submit" 
                  variant="primary" 
                  size="lg"
                  disabled={loading || !token}
                  loading={loading}
                  fullWidth
                >
                  {loading ? t(locale, "searching") : t(locale, "ask")}
                </Button>
              </form>
            </Card>
          </div>
          
          {/* Suggested Questions */}
          {!out && token && suggestions.length > 0 && (
            <SuggestedQuestions
              questions={suggestions}
              onSelect={(question) => ask(question)}
              locale={locale}
            />
          )}
          
          {/* Example Questions */}
          {!out && token && suggestions.length === 0 && (
            <div className={styles.examplesGrid}>
              {EXAMPLES[locale].map(ex => (
                <Button 
                  key={ex} 
                  variant="ghost" 
                  onClick={() => ask(ex)} 
                  disabled={!token}
                >
                  {ex}
                </Button>
              ))}
            </div>
          )}
          
          {/* Error Message */}
          {error && (
            <div className={styles.errorMessage} role="alert">
              {error}
            </div>
          )}
          
          {/* Loading State */}
          {loading && (
            <div className={styles.skeleton} aria-live="polite">
              <div className={styles.skeletonLine} />
              <div className={styles.skeletonLine} />
              <div className={styles.skeletonLine} />
            </div>
          )}
          
          {/* History */}
          {history.length > 0 && (
            <Card variant="outlined" padding="md">
              <Card.Header>
                <Card.Title>{t(locale, "history")}</Card.Title>
              </Card.Header>
              <Card.Content>
                <ul className={styles.historyList}>
                  {history.slice(0, 10).map((h: any) => (
                    <li key={h.id} className={styles.historyItem}>
                      {h.title}
                    </li>
                  ))}
                </ul>
              </Card.Content>
            </Card>
          )}
          
          {/* Upload Section */}
          <Card variant="outlined" padding="md">
            <Card.Header>
              <Card.Title>{t(locale, "upload")}</Card.Title>
              <Card.Description>Upload PDF, TXT, MD, DOCX, or CSV files</Card.Description>
            </Card.Header>
            <Card.Content>
              <form onSubmit={e => { e.preventDefault(); doUpload(); }} className={styles.uploadForm}>
                <Input
                  id="up"
                  type="file"
                  accept=".pdf,.txt,.md,.docx,.csv"
                  onChange={e => setFile(e.target.files?.[0] ?? null)}
                />
                <Button 
                  type="submit" 
                  variant="primary"
                  disabled={!file || !token}
                >
                  {t(locale, "upload")}
                </Button>
                {uploadState && (
                  <div className={styles.uploadStatus} aria-live="polite">
                    {uploadState}
                  </div>
                )}
              </form>
            </Card.Content>
          </Card>
        </>
      )}
      {/* Answer Section */}
      {out && (
        <Card variant="elevated" padding="lg">
          <div className={styles.answerHeader}>
            <h2>Answer</h2>
            <Button 
              variant="ghost" 
              size="sm"
              onClick={copyAnswer} 
              aria-label={t(locale, "copy")}
            >
              {copied ? "✓ Copied" : t(locale, "copy")}
            </Button>
          </div>
          <Card.Content>
            <p className={styles.answerText}>{out.answer}</p>
            <div className={styles.metadataRow}>
              <span className={`${styles.badge} ${styles.badgeSuccess}`}>
                {t(locale, "relevance")} {out.confidence}
              </span>
              {out.abstained && (
                <span className={`${styles.badge} ${styles.badgeWarning}`}>
                  {t(locale, "abstention")}
                </span>
              )}
              {out.limitations && (
                <span className={styles.badge}>
                  {out.limitations.join("; ")}
                </span>
              )}
            </div>
            <h3>{t(locale, "evidence")}</h3>
            <ol className={styles.citationsList}>
              {out.citations?.map((c: any, i: number) => (
                <li key={i} className={styles.citationItem}>
                  <a 
                    href={API + "/api/v1/documents/" + c.document_id + "/pages/" + c.page_number}
                    className={styles.citationLink}
                  >
                    {c.document_title} — p.{c.page_number}
                  </a>
                  <blockquote className={styles.citationQuote}>
                    {c.quoted_evidence}
                  </blockquote>
                </li>
              ))}
            </ol>
          </Card.Content>
        </Card>
      )}
      <ProjectInfo locale={locale} />
    </div>
  );
}

function ProjectInfo({ locale }: { locale: Locale }) {
  const L = {
    fr: { title: "À propos du projet", p: "FinanceAI est un projet de démonstration indépendant — une plateforme RAG multilingue, fondée sur des preuves, pour la documentation des finances publiques (FR · عربي · EN · ES).", stats: [["Hybrid RAG", "dense + FTS fusionnés (RRF)"], ["94,6 %", "évaluation synthétique (56 cas)"], ["21/21", "vérifications de staging"], ["4 langues", "FR · AR (RTL) · EN · ES"]], how: [["1. Ingestion", "PDF/TXT découpés et indexés"], ["2. Retrieval hybride", "vecteurs + plein-texte"], ["3. Réponse", "citée ou abstention"]], cta: "Explorer les fonctionnalités" },
    en: { title: "About the project", p: "FinanceAI is an independent demonstration project — a multilingual, evidence-grounded RAG platform for public-finance documentation (FR · عربي · EN · ES).", stats: [["Hybrid RAG", "dense + FTS fused (RRF)"], ["94.6%", "synthetic evaluation (56 cases)"], ["21/21", "staging verifications"], ["4 languages", "FR · AR (RTL) · EN · ES"]], how: [["1. Ingestion", "PDF/TXT parsed & indexed"], ["2. Hybrid retrieval", "vectors + full-text"], ["3. Answer", "cited or abstention"]], cta: "Explore features" },
    ar: { title: "عن المشروع", p: "FinanceAI مشروع عرض توضيحي مستقل — منصة ذكاء اصطناعي متعددة اللغات وموثقة بالأدلة لوثائق المالية العامة.", stats: [["Hybrid RAG", "دمج المتجهات والنص الكامل"], ["94.6%", "تقييم اصطناعي (56 حالة)"], ["21/21", "تحققات الإطلاق"], ["4 لغات", "فرنسية · عربية · إنجليزية · إسبانية"]], how: [["١. الاستيعاب", "تفكيك الملفات وفهرستها"], ["٢. الاسترجاع الهجين", "متجهات + نص كامل"], ["٣. الإجابة", "موثقة أو امتناع"]], cta: "استكشف المزايا" },
    es: { title: "Sobre el proyecto", p: "FinanceAI es un proyecto de demostración independiente — una plataforma RAG multilingüe y fundamentada en evidencia para documentación de finanzas públicas.", stats: [["RAG híbrido", "denso + FTS fusionados (RRF)"], ["94,6 %", "evaluación sintética (56 casos)"], ["21/21", "verificaciones de staging"], ["4 idiomas", "FR · AR (RTL) · EN · ES"]], how: [["1. Ingesta", "PDF/TXT analizados e indexados"], ["2. Recuperación híbrida", "vectores + texto completo"], ["3. Respuesta", "citada o abstención"]], cta: "Explorar funciones" },
  } as Record<Locale, any>;
  const d = L[locale] ?? L.en;
  
  return (
    <div className={styles.projectInfo}>
      <Card variant="glass" padding="xl">
        <Card.Header>
          <Card.Title>{d.title}</Card.Title>
          <Card.Description>{d.p}</Card.Description>
        </Card.Header>
        <Card.Content>
          <div className={styles.statsGrid}>
            {d.stats.map(([value, label]: string[]) => (
              <div key={label} className={styles.statCard}>
                <div className={styles.statValue}>{value}</div>
                <div className={styles.statLabel}>{label}</div>
              </div>
            ))}
          </div>
          <div className={styles.howItWorksGrid}>
            {d.how.map(([title, desc]: string[]) => (
              <div key={title} className={styles.stepCard}>
                <div className={styles.stepTitle}>{title}</div>
                <p className={styles.stepDescription}>{desc}</p>
              </div>
            ))}
          </div>
        </Card.Content>
        <Card.Footer>
          <Link href="/features">
            <Button variant="primary" size="lg">
              {d.cta}
            </Button>
          </Link>
        </Card.Footer>
      </Card>
    </div>
  );
}
