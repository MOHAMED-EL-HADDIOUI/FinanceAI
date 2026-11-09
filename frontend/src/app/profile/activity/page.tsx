"use client";

import { useEffect, useState, useCallback } from "react";
import { apiFetch } from "@/services/api";

interface ActivityItem {
  event_type: string;
  occurred_at: string;
}

export default function MyActivity() {
  const [data, setData] = useState<ActivityItem[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const r = await apiFetch("/api/v1/activity/me");
      if (r.status === 401 || r.status === 403) {
        setError("Please log in first via /login");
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
    <main style={{ maxWidth: 900, margin: "auto", padding: 24 }}>
      <h1>My Activity</h1>
      {error && <p role="alert" style={{ color: "var(--red)" }}>{error}</p>}
      <button onClick={load}>Reload</button>
      {data && (
        <ul>
          {data.map((e: ActivityItem, i: number) => (
            <li key={i}>{e.event_type} {e.occurred_at}</li>
          ))}
        </ul>
      )}
    </main>
  );
}
