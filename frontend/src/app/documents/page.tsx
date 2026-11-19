"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { API } from "../../lib/config";
import { t } from "../../i18n/dict";
import { useLocale } from "../../hooks/useLang";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import styles from "./page.module.css";

export default function DocumentsPage() {
  const { locale } = useLocale();
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [docs, setDocs] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("");
  const [status, setStatus] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState("");
  const [job, setJob] = useState("");
  const [loading, setLoading] = useState(false);
  const [view, setView] = useState<"grid" | "list">("grid");

  async function login() {
    setLoading(true);
    try {
      const r = await fetch(API + "/api/v1/auth/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password: pw }),
        credentials: "include"
      });
      if (r.ok) {
        const data = await r.json();
        setToken(data.access_token);
        setMsg("");
      } else {
        setMsg("Login failed");
      }
    } catch {
      setMsg("Connection error");
    } finally {
      setLoading(false);
    }
  }

  async function load(tok: string) {
    const r = await fetch(API + "/api/v1/documents", {
      headers: { Authorization: "Bearer " + tok }
    });
    if (r.ok) setDocs(await r.json());
  }

  useEffect(() => {
    if (token) load(token);
  }, [token]);

  async function upload() {
    if (!file || !token) return;
    setMsg("Uploading...");
    setLoading(true);
    
    const fd = new FormData();
    fd.append("file", file);
    
    try {
      const r = await fetch(API + "/api/v1/documents", {
        method: "POST",
        headers: { Authorization: "Bearer " + token },
        body: fd
      });
      const j = await r.json().catch(() => ({}));
      
      if (r.ok) {
        setMsg(j.processing_status || "Upload successful");
        setJob(j.job_id || "");
        setFile(null);
        load(token);
        
        // Poll ingestion status
        if (j.id) {
          let n = 0;
          const poll = setInterval(async () => {
            n++;
            try {
              const s = await (await fetch(`${API}/api/v1/documents/${j.id}/ingestion-status`, {
                headers: { Authorization: "Bearer " + token }
              })).json();
              setMsg(`Processing: ${s.status}`);
              if (s.status === "ready" || s.status === "dead_letter" || s.status === "failed" || n > 20) {
                clearInterval(poll);
                load(token);
                setMsg(s.status === "ready" ? "Document ready!" : `Processing ${s.status}`);
              }
            } catch {
              if (n > 20) clearInterval(poll);
            }
          }, 1500);
        }
      } else {
        setMsg(j.detail || ("Upload failed: " + r.status));
      }
    } catch {
      setMsg("Upload failed: connection error");
    } finally {
      setLoading(false);
    }
  }

  const filtered = docs.filter(d =>
    (!q || (d.title || "").toLowerCase().includes(q.toLowerCase())) &&
    (!cat || d.category === cat) &&
    (!status || d.lifecycle_status === status || 
      (status === "published" ? d.lifecycle_status === "in_force" : 
       status === "active" ? d.status === "active" : true))
  );

  const categories = [...Array.from(new Set(docs.map(d => d.category)))].filter(Boolean);

  // Login screen
  if (!token) {
    return (
      <div className={styles.container}>
        <div className={styles.header}>
          <h1 className={styles.title}>{t(locale, "docs")}</h1>
        </div>
        <div className={styles.loginContainer}>
          <Card variant="elevated" padding="xl">
            <Card.Header>
              <Card.Title>Sign in to access documents</Card.Title>
              <Card.Description>Login to view and manage your document library</Card.Description>
            </Card.Header>
            <Card.Content>
              <form onSubmit={(e) => { e.preventDefault(); login(); }} className={styles.loginForm}>
                <Input
                  label="Email"
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  autoComplete="email"
                  required
                />
                <Input
                  label="Password"
                  type="password"
                  value={pw}
                  onChange={e => setPw(e.target.value)}
                  autoComplete="current-password"
                  required
                />
                <Button type="submit" variant="primary" size="lg" fullWidth loading={loading}>
                  {t(locale, "login")}
                </Button>
                {msg && <div className={styles.errorMessage} role="alert">{msg}</div>}
              </form>
            </Card.Content>
          </Card>
        </div>
      </div>
    );
  }

  // Main document library
  return (
    <div className={styles.container} dir={locale === "ar" ? "rtl" : "ltr"}>
      <div className={styles.header}>
        <h1 className={styles.title}>{t(locale, "docs")}</h1>
        <div className={styles.headerActions}>
          <div className={styles.viewToggle}>
            <button
              className={`${styles.viewButton} ${view === "grid" ? styles.active : ""}`}
              onClick={() => setView("grid")}
              aria-label="Grid view"
            >
              ⊞
            </button>
            <button
              className={`${styles.viewButton} ${view === "list" ? styles.active : ""}`}
              onClick={() => setView("list")}
              aria-label="List view"
            >
              ☰
            </button>
          </div>
        </div>
      </div>

      {/* Upload Section */}
      <Card variant="outlined" padding="lg" className={styles.uploadCard}>
        <div className={styles.uploadContent}>
          <div className={styles.uploadInfo}>
            <h3 className={styles.uploadTitle}>{t(locale, "upload")}</h3>
            <p className={styles.uploadDescription}>
              Upload PDF, TXT, MD, DOCX, or CSV files
            </p>
          </div>
          <div className={styles.uploadActions}>
            <Input
              type="file"
              accept=".pdf,.txt,.md,.docx,.csv"
              onChange={e => setFile(e.target.files?.[0] ?? null)}
              aria-label="file"
            />
            <Button
              variant="primary"
              disabled={!file || loading}
              loading={loading}
              onClick={upload}
            >
              {loading ? "Uploading..." : t(locale, "upload")}
            </Button>
          </div>
          {msg && (
            <div className={styles.uploadStatus} aria-live="polite">
              {msg}
              {job && <span className={styles.jobId}> · Job {job}</span>}
            </div>
          )}
        </div>
      </Card>

      {/* Filters Section */}
      <div className={styles.filters}>
        <Input
          placeholder="Search documents..."
          value={q}
          onChange={e => setQ(e.target.value)}
          aria-label="Search documents"
          className={styles.searchInput}
        />
        <select
          value={cat}
          onChange={e => setCat(e.target.value)}
          aria-label="Category"
          className={styles.select}
        >
          <option value="">All categories</option>
          {categories.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <select
          value={status}
          onChange={e => setStatus(e.target.value)}
          aria-label="Status"
          className={styles.select}
        >
          <option value="">All statuses</option>
          <option value="draft">Draft</option>
          <option value="under_review">Under Review</option>
          <option value="validated">Validated</option>
          <option value="in_force">In Force</option>
          <option value="published">Published</option>
          <option value="withdrawn">Withdrawn</option>
        </select>
      </div>

      {/* Results Count */}
      <div className={styles.resultsBar}>
        <span className={styles.resultsCount}>
          {filtered.length} {filtered.length === 1 ? "document" : "documents"}
        </span>
      </div>

      {/* Documents Display */}
      {filtered.length === 0 ? (
        <Card variant="outlined" padding="xl">
          <div className={styles.emptyState}>
            <div className={styles.emptyIcon}>📄</div>
            <h3 className={styles.emptyTitle}>No documents found</h3>
            <p className={styles.emptyDescription}>
              {docs.length === 0
                ? "Upload your first document to get started"
                : "Try adjusting your filters or search term"}
            </p>
          </div>
        </Card>
      ) : view === "grid" ? (
        <div className={styles.grid}>
          {filtered.map(d => (
            <Card key={d.id} variant="elevated" padding="lg" hoverable className={styles.docCard}>
              <div className={styles.docHeader}>
                <div className={styles.docIcon}>📄</div>
                <div className={styles.docBadge} data-status={d.lifecycle_status}>
                  {d.lifecycle_status}
                </div>
              </div>
              <h3 className={styles.docTitle}>
                <Link href={`${API}/api/v1/documents/${d.id}/pages/1`}>
                  {d.title}
                </Link>
              </h3>
              <div className={styles.docMeta}>
                <span className={styles.metaItem}>
                  <strong>Category:</strong> {d.category}
                </span>
                <span className={styles.metaItem}>
                  <strong>Language:</strong> {d.language}
                </span>
                <span className={styles.metaItem}>
                  <strong>Status:</strong> {d.processing_status}
                </span>
              </div>
              <div className={styles.docFooter}>
                <span className={styles.footerItem}>{d.chunks} chunks</span>
                <span className={styles.footerItem}>
                  {d.reading_time_formatted || "—"}
                </span>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <Card variant="outlined" padding="none">
          <div className={styles.tableContainer}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Lang</th>
                  <th>Lifecycle</th>
                  <th>Processing</th>
                  <th>Chunks</th>
                  <th>Reading Time</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(d => (
                  <tr key={d.id}>
                    <td className={styles.titleCell}>
                      <Link href={`${API}/api/v1/documents/${d.id}/pages/1`}>
                        {d.title}
                      </Link>
                    </td>
                    <td>{d.category}</td>
                    <td>{d.language}</td>
                    <td>
                      <span className={styles.statusBadge} data-status={d.lifecycle_status}>
                        {d.lifecycle_status}
                      </span>
                    </td>
                    <td>{d.processing_status}</td>
                    <td>{d.chunks}</td>
                    <td>{d.reading_time_formatted || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
