"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { API } from "../../lib/config";
import { t } from "../../i18n/dict";
import { useLocale } from "../../hooks/useLang";

export default function DocumentsPage() {
  const { locale } = useLocale();
  const [token, setToken] = useState(""); const [email, setEmail] = useState(""); const [pw, setPw] = useState("");
  const [docs, setDocs] = useState<any[]>([]); const [q, setQ] = useState(""); const [cat, setCat] = useState("");
  const [status, setStatus] = useState(""); const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState(""); const [job, setJob] = useState("");

  async function login() {
    const r = await fetch(API + "/api/v1/auth/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password: pw }), credentials: "include" });
    if (r.ok) setToken((await r.json()).access_token); else setMsg("login failed");
  }
  async function load(tok: string) {
    const r = await fetch(API + "/api/v1/documents", { headers: { Authorization: "Bearer " + tok } });
    if (r.ok) setDocs(await r.json());
  }
  useEffect(() => { if (token) load(token); }, [token]);

  async function upload() {
    if (!file || !token) return; setMsg("…");
    const fd = new FormData(); fd.append("file", file);
    const r = await fetch(API + "/api/v1/documents", { method: "POST", headers: { Authorization: "Bearer " + token }, body: fd });
    const j = await r.json().catch(() => ({}));
    if (r.ok) {
      setMsg(j.processing_status || "ok"); setJob(j.job_id || ""); load(token);
      // Poll ingestion status until ready/failed
      if (j.id) {
        let n = 0; const poll = setInterval(async () => {
          n++;
          try {
            const s = await (await fetch(`${API}/api/v1/documents/${j.id}/ingestion-status`, { headers: { Authorization: "Bearer " + token } })).json();
            setMsg(`ingestion: ${s.status}`);
            if (s.status === "ready" || s.status === "dead_letter" || s.status === "failed" || n > 20) { clearInterval(poll); load(token); }
          } catch { if (n > 20) clearInterval(poll); }
        }, 1500);
      }
    }
    else setMsg(j.detail || ("status " + r.status));
  }

  const filtered = docs.filter(d =>
    (!q || (d.title || "").toLowerCase().includes(q.toLowerCase())) &&
    (!cat || d.category === cat) &&
    (!status || d.lifecycle_status === status || (status === "published" ? d.lifecycle_status === "in_force" : status === "active" ? d.status === "active" : true))
  );

  if (!token) return (<main>
    <h1>{t(locale, "docs")}</h1>
    <section className="card"><label>Email <input value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" /></label>
      <label style={{ marginTop: 8 }}>Password <input type="password" value={pw} onChange={e => setPw(e.target.value)} autoComplete="current-password" /></label>
      <button className="btn-primary" style={{ marginTop: 12 }} onClick={login}>{t(locale, "login")}</button>{msg && <p role="alert">{msg}</p>}</section>
  </main>);

  return (<main dir={locale === "ar" ? "rtl" : "ltr"}>
    <h1>{t(locale, "docs")}</h1>
    <section className="card" style={{ marginBottom: 16 }}>
      <label>{t(locale, "upload")} <input type="file" accept=".pdf,.txt,.md,.docx,.csv" onChange={e => setFile(e.target.files?.[0] ?? null)} aria-label="file" /></label>
      <button className="btn-primary" disabled={!file} onClick={upload} style={{ marginTop: 8 }}>{t(locale, "upload")}</button>
      <span aria-live="polite" style={{ marginInlineStart: 8 }}>{msg}{job && <> · job {job}</>}</span>
    </section>
    <div className="row-spread" style={{ marginBottom: 12 }}>
      <input placeholder="Search" value={q} onChange={e => setQ(e.target.value)} aria-label="Search documents" style={{ maxWidth: 220 }} />
      <select value={cat} onChange={e => setCat(e.target.value)} aria-label="Category"><option value="">All categories</option>{[...Array.from(new Set(docs.map(d => d.category)))].map(c => <option key={c}>{c}</option>)}</select>
      <select value={status} onChange={e => setStatus(e.target.value)} aria-label="Status"><option value="">All statuses</option><option value="draft">draft</option><option value="under_review">under_review</option><option value="validated">validated</option><option value="in_force">in_force</option><option value="published">published</option><option value="withdrawn">withdrawn</option></select>
    </div>
    {filtered.length === 0 ? <p>No documents — upload one above.</p> :
      <table className="data"><thead><tr><th>Title</th><th>Category</th><th>Lang</th><th>Lifecycle</th><th>Processing</th><th>Chunks</th></tr></thead>
        <tbody>{filtered.map(d => <tr key={d.id}><td><Link href={`${API}/api/v1/documents/${d.id}/pages/1`}>{d.title}</Link></td><td>{d.category}</td><td>{d.language}</td><td>{d.lifecycle_status}</td><td>{d.processing_status}</td><td>{d.chunks}</td></tr>)}</tbody></table>}
  </main>);
}
