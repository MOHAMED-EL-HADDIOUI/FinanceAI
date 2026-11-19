"use client";

import { useEffect, useState, useCallback } from "react";
import { apiFetch } from "@/services/api";
import { Card, Button } from "@/components/ui";
import styles from "./page.module.css";

interface ActivityItem {
  event_type: string;
  occurred_at: string;
}

export default function MyActivity() {
  const [data, setData] = useState<ActivityItem[] | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const r = await apiFetch("/api/v1/activity/me");
      if (r.status === 401 || r.status === 403) {
        setError("Please log in first via /login");
        setData(null);
        return;
      }
      if (!r.ok) throw new Error("Request failed " + r.status);
      setData(await r.json());
    } catch (e: any) {
      setError(e.message);
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    }).format(date);
  };

  const getEventIcon = (eventType: string) => {
    if (eventType.includes('login')) return '🔐';
    if (eventType.includes('document')) return '📄';
    if (eventType.includes('query')) return '💬';
    if (eventType.includes('upload')) return '📤';
    if (eventType.includes('delete')) return '🗑️';
    return '📌';
  };

  return (
    <main className={styles.container}>
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h1 className={styles.title}>My Activity</h1>
          <p className={styles.subtitle}>Track your recent actions and events</p>
        </div>
        <Button onClick={load} variant="secondary" size="md" disabled={loading}>
          {loading ? 'Loading...' : 'Reload'}
        </Button>
      </div>

      {error && (
        <Card variant="elevated" className={styles.errorCard}>
          <Card.Content>
            <p className={styles.errorMessage} role="alert">{error}</p>
          </Card.Content>
        </Card>
      )}

      {loading && !data && (
        <div className={styles.loadingState}>
          <div className={styles.spinner}></div>
          <p className={styles.loadingText}>Loading activity...</p>
        </div>
      )}

      {!loading && !error && data && data.length === 0 && (
        <Card variant="outlined" className={styles.emptyState}>
          <div className={styles.emptyIcon}>📭</div>
          <Card.Title>No Activity Yet</Card.Title>
          <Card.Description>
            Your activity feed is empty. Start using the platform to see your events here.
          </Card.Description>
        </Card>
      )}

      {!loading && !error && data && data.length > 0 && (
        <div className={styles.activityList}>
          {data.map((item: ActivityItem, index: number) => (
            <Card key={index} variant="outlined" className={styles.activityCard}>
              <div className={styles.activityIcon}>{getEventIcon(item.event_type)}</div>
              <div className={styles.activityContent}>
                <div className={styles.activityType}>{item.event_type}</div>
                <div className={styles.activityTime}>{formatDate(item.occurred_at)}</div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </main>
  );
}
