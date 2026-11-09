"use client";

import { useEffect, useState, useCallback } from "react";
import { apiFetch } from "@/services/api";

interface ActivityItem {
  event_type: string;
  actor_role: string;
  occurred_at: string;
}

export default function Activity() {
  const [data, setData] = useState<ActivityItem[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const r = await apiFetch("/api/v1/admin/activity");
      if (r.status === 401 || r.status === 403) {
        setError("Unauthorized: Please log in with an admin account via /login");
        return;
      }
      if (!r.ok) throw new Error("Request failed " + r.status);
      setData(await r.json());
      setError("");
    } catch (e: any) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <main>
      <h1>Activity Dashboard</h1>
      {error && <p role="alert" style={{ color: "var(--red)" }}>{error}</p>}
      <button className="btn-primary" onClick={load}>Reload</button>
      {data && data.map((e: ActivityItem, i: number) => (
        <section key={i} className="card" style={{ marginTop: 10 }}>
          {e.event_type} <span className="badge badge-ok">{e.actor_role}</span> {e.occurred_at}
        </section>
      ))}
    </main>
  );
}
