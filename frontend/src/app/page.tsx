"use client";
import { useState } from "react";
import { API, IS_DEMO_BUILD } from "../lib/config";
import { t, dirFor, type Locale } from "../i18n/dict";
import { useLocale } from "../hooks/useLang";
import { LOGO_SRC, LOGO_ALT } from "../lib/logo";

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

  async function loadHistory(tok: string) {
    try { const r = await fetch(API + "/api/v1/conversations", { headers: { Authorization: "Bearer " + tok } }); if (r.ok) setHistory(await r.json()); } catch {}
  }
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
    <div dir={dirFor(locale)}>
      <header>
        <div className="row-spread">
          <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
            <img src={LOGO_SRC} alt={LOGO_ALT} width={36} height={36} style={{ borderRadius: 8 }} />
            <h1 style={{ margin: 0 }}>{t(locale, "chatTitle")}</h1>
          </span>
          <label>{t(locale, "language")}{" "}<select aria-label={t(locale, "language")} value={locale} onChange={e => change(e.target.value as Locale)}>
            <option value="fr">Français</option><option value="ar">العربية</option><option value="en">English</option><option value="es">Español</option>
          </select></label>
        </div>
        <p style={{ color: "var(--muted)" }}>{t(locale, "tagline")}</p>
        <span className="badge badge-demo">{t(locale, "demoBadge")}</span>
      </header>

      {!token ? (
        <section className="card" style={{ marginTop: 20 }}>
          <label htmlFor="email">Email</label>
          <input id="email" type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} />
          <label htmlFor="pw" style={{ marginTop: 8 }}>{t(locale, "question") === "Question" ? "Password" : "Mot de passe"}</label>
          <input id="pw" type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} />
          <button className="btn-primary" style={{ marginTop: 12 }} onClick={doLogin}>{t(locale, "login")}</button>
          {IS_DEMO_BUILD && <p style={{ fontSize: 13, color: "var(--muted)" }}>Demo build: prefill via env-supported demo accounts in docs.</p>}
          {error && <p role="alert">{error}</p>}
        </section>
      ) : (
        <section className="card" style={{ marginTop: 20 }} aria-label="Settings">
          <label>{t(locale, "retrieval")} <select value={mode} onChange={e => setMode(e.target.value)} aria-label={t(locale, "retrieval")}><option value="hybrid">Hybrid</option><option value="semantic">Semantic</option><option value="lexical">Lexical</option></select></label>
          <label style={{ marginTop: 8 }}>{t(locale, "generation")} <select value={llmMode} onChange={e => setLlmMode(e.target.value)} aria-label={t(locale, "generation")}><option value="extractive">{t(locale, "extractive")}</option><option value="llm">{t(locale, "llm")}</option></select></label>
          <label><input type="checkbox" checked={rerank} onChange={e => setRerank(e.target.checked)} style={{ width: "auto" }} /> {t(locale, "rerank")}</label>
        </section>
      )}

      <form onSubmit={e => { e.preventDefault(); ask(); }} style={{ marginTop: 16 }}>
        <label htmlFor="q">{t(locale, "question")}</label>
        <input id="q" value={q} onChange={e => setQ(e.target.value)} placeholder="Posez votre question / اسأل سؤالك" autoFocus disabled={!token} />
        <button className="btn-primary" type="submit" disabled={loading || !token} style={{ marginTop: 10 }} aria-disabled={loading || !token}>{loading ? t(locale, "searching") : t(locale, "ask")}</button>
      </form>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 }}>
        {EXAMPLES[locale].map(ex => <button key={ex} className="btn-ghost" onClick={() => ask(ex)} disabled={!token}>{ex}</button>)}
      </div>
      {error && <p role="alert" style={{ color: "var(--red)" }}>{error}</p>}
      {loading && <div className="skeleton" aria-live="polite" style={{ marginTop: 12 }}><div /><div /></div>}
      {history.length > 0 && <section className="card" style={{ marginTop: 20 }} aria-label="History"><h3>{t(locale, "history")}</h3><ul>{history.slice(0, 10).map((h: any) => <li key={h.id}>{h.title}</li>)}</ul></section>}
      <form onSubmit={e => { e.preventDefault(); doUpload(); }} className="card" style={{ marginTop: 20 }}>
        <label htmlFor="up">{t(locale, "upload")}</label>
        <input id="up" type="file" accept=".pdf,.txt,.md,.docx,.csv" onChange={e => setFile(e.target.files?.[0] ?? null)} />
        <button className="btn-primary" type="submit" disabled={!file || !token} style={{ marginTop: 8 }}>{t(locale, "upload")}</button>
        <span aria-live="polite" style={{ marginInlineStart: 8 }}>{uploadState}</span>
      </form>
      {out && (
        <section className="card" style={{ marginTop: 20 }} aria-live="polite">
          <div className="row-spread"><button className="btn-ghost" onClick={copyAnswer} aria-label={t(locale, "copy")}>{copied ? "✓" : t(locale, "copy")}</button></div>
          <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>{out.answer}</p>
          <p><span className="badge badge-ok">{t(locale, "relevance")} {out.confidence}</span> {out.abstained && <span className="badge badge-warn">{t(locale, "abstention")}</span>} {out.limitations?.join("; ")}</p>
          <h3>{t(locale, "evidence")}</h3>
          <ol>{out.citations?.map((c: any, i: number) => <li key={i} style={{ marginBottom: 12 }}><a href={API + "/api/v1/documents/" + c.document_id + "/pages/" + c.page_number}>[{i + 1}] {c.document_title} — p.{c.page_number}</a><blockquote style={{ background: "var(--bg)", padding: 10, borderRadius: 8 }}>{c.quoted_evidence}</blockquote></li>)}</ol>
        </section>
      )}
    </div>
  );
}
