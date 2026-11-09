"use client";

import { useEffect, useState, useCallback } from "react";
import { apiFetch } from "@/services/api";

interface ReviewDoc {
  id: string;
  title: string;
  lifecycle_status: string;
}

export default function ReviewQueue() {
  const [queue, setQueue] = useState<ReviewDoc[]>([]);
  const [gov, setGov] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const qRes = await apiFetch("/api/v1/admin/documents/review-queue");
      if (qRes.ok) {
        setQueue(await qRes.json());
      } else if (qRes.status === 401 || qRes.status === 403) {
        setError("Unauthorized: Please log in as an admin/reviewer");
      }
      const gRes = await apiFetch("/api/v1/admin/governance/dashboard");
      if (gRes.ok) {
        setGov(await gRes.json());
      }
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function act(id: string, action: string) {
    const r = await apiFetch(`/api/v1/documents/${id}/${action}`, { method: "POST" });
    alert(action + ": " + r.status);
    load();
  }

  return (
    <main>
      <h1>Review Queue</h1>
      {error && <p role="alert" style={{ color: "var(--red)" }}>{error}</p>}
      <button className="btn-primary" onClick={load}>Reload</button>
      {loading && <p>Loading…</p>}
      {gov && (
        <section className="card" style={{ marginTop: 16 }}>
          <pre>{JSON.stringify(gov, null, 2)}</pre>
        </section>
      )}
      {queue.length === 0 ? (
        <p>No pending reviews.</p>
      ) : (
        queue.map((d: ReviewDoc) => (
          <section key={d.id} className="card" style={{ marginTop: 12 }}>
            <b>{d.title}</b> <span className="badge badge-warn">{d.lifecycle_status}</span>
            <div style={{ marginTop: 8 }}>
              <button className="btn-teal" onClick={() => act(d.id, "approve")}>Approve</button>{" "}
              <button className="btn-ghost" onClick={() => act(d.id, "reject")}>Reject</button>
            </div>
          </section>
        ))
      )}
    </main>
  );
}
