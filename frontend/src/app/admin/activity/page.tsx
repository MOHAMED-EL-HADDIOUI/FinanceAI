"use client";

import { useEffect, useState, useCallback } from "react";
import { apiFetch } from "@/services/api";
import { Card, Button } from "@/components/ui";
import styles from "./page.module.css";

interface ActivityItem {
  event_type: string;
  actor_role: string;
  occurred_at: string;
}

export default function Activity() {
  const [data, setData] = useState<ActivityItem[] | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const r = await apiFetch("/api/v1/admin/activity");
      if (r.status === 401 || r.status === 403) {
        setError("Unauthorized: Please log in with an admin account via /login");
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
    if (eventType.includes('admin')) return '⚙️';
    if (eventType.includes('review')) return '✅';
    return '📌';
  };

  const getRoleBadgeClass = (role: string) => {
    if (role === 'ADMIN') return styles.badgeAdmin;
    if (role === 'DOCUMENT_MANAGER') return styles.badgeManager;
    if (role === 'REVIEWER') return styles.badgeReviewer;
    return styles.badgeUser;
  };

  return (
    <main className={styles.container}>
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h1 className={styles.title}>Activity Dashboard</h1>
          <p className={styles.subtitle}>Monitor all user actions and system events</p>
        </div>
        <Button onClick={load} variant="primary" size="md" disabled={loading}>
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
          <p className={styles.loadingText}>Loading activity dashboard...</p>
        </div>
      )}

      {!loading && !error && data && data.length === 0 && (
        <Card variant="outlined" className={styles.emptyState}>
          <div className={styles.emptyIcon}>📭</div>
          <Card.Title>No Activity Yet</Card.Title>
          <Card.Description>
            No system activity has been recorded yet. This dashboard will populate as users interact with the platform.
          </Card.Description>
        </Card>
      )}

      {!loading && !error && data && data.length > 0 && (
        <div className={styles.activityList}>
          {data.map((item: ActivityItem, index: number) => (
            <Card key={index} variant="outlined" className={styles.activityCard}>
              <div className={styles.activityIcon}>{getEventIcon(item.event_type)}</div>
              <div className={styles.activityContent}>
                <div className={styles.activityTop}>
                  <span className={styles.activityType}>{item.event_type}</span>
                  <span className={`${styles.roleBadge} ${getRoleBadgeClass(item.actor_role)}`}>
                    {item.actor_role}
                  </span>
                </div>
                <div className={styles.activityTime}>{formatDate(item.occurred_at)}</div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </main>
  );
}
