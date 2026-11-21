"use client";

import { useEffect, useState, useCallback } from "react";
import { apiFetch } from "@/services/api";
import { Card, Button } from "@/components/ui";
import styles from "./page.module.css";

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
  const [actionLoading, setActionLoading] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const qRes = await apiFetch("/api/v1/admin/documents/review-queue");
      if (qRes.ok) {
        const qData = await qRes.json();
        setQueue(Array.isArray(qData) ? qData : (qData?.items ?? []));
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
    setActionLoading(id + action);
    try {
      const r = await apiFetch(`/api/v1/documents/${id}/${action}`, { method: "POST" });
      if (r.ok) {
        alert(`${action === 'approve' ? 'Approved' : 'Rejected'} successfully`);
        load();
      } else {
        alert(`${action} failed: ${r.status}`);
      }
    } catch (e: any) {
      alert(`${action} error: ${e.message}`);
    } finally {
      setActionLoading(null);
    }
  }

  const getStatusBadgeClass = (status: string) => {
    if (status.toLowerCase().includes('pending')) return styles.badgePending;
    if (status.toLowerCase().includes('approved')) return styles.badgeApproved;
    if (status.toLowerCase().includes('rejected')) return styles.badgeRejected;
    return styles.badgeDefault;
  };

  return (
    <main className={styles.container}>
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h1 className={styles.title}>Review Queue</h1>
          <p className={styles.subtitle}>Approve or reject pending documents</p>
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

      {loading && (
        <div className={styles.loadingState}>
          <div className={styles.spinner}></div>
          <p className={styles.loadingText}>Loading review queue...</p>
        </div>
      )}

      {!loading && gov && (
        <Card variant="outlined" className={styles.govCard}>
          <Card.Header>
            <Card.Title>Governance Dashboard</Card.Title>
            <Card.Description>System-wide governance metrics</Card.Description>
          </Card.Header>
          <Card.Content>
            <pre className={styles.govData}>{JSON.stringify(gov, null, 2)}</pre>
          </Card.Content>
        </Card>
      )}

      {!loading && !error && queue.length === 0 && (
        <Card variant="outlined" className={styles.emptyState}>
          <div className={styles.emptyIcon}>✅</div>
          <Card.Title>No Pending Reviews</Card.Title>
          <Card.Description>
            All documents have been reviewed. The queue is empty.
          </Card.Description>
        </Card>
      )}

      {!loading && !error && queue.length > 0 && (
        <div className={styles.queueList}>
          {queue.map((doc: ReviewDoc) => (
            <Card key={doc.id} variant="outlined" className={styles.reviewCard}>
              <Card.Header>
                <div className={styles.reviewHeader}>
                  <Card.Title className={styles.docTitle}>{doc.title}</Card.Title>
                  <span className={`${styles.statusBadge} ${getStatusBadgeClass(doc.lifecycle_status)}`}>
                    {doc.lifecycle_status}
                  </span>
                </div>
              </Card.Header>
              <Card.Footer className={styles.reviewActions}>
                <Button
                  onClick={() => act(doc.id, "approve")}
                  variant="success"
                  size="md"
                  disabled={actionLoading === doc.id + 'approve'}
                >
                  {actionLoading === doc.id + 'approve' ? 'Approving...' : '✓ Approve'}
                </Button>
                <Button
                  onClick={() => act(doc.id, "reject")}
                  variant="danger"
                  size="md"
                  disabled={actionLoading === doc.id + 'reject'}
                >
                  {actionLoading === doc.id + 'reject' ? 'Rejecting...' : '✗ Reject'}
                </Button>
              </Card.Footer>
            </Card>
          ))}
        </div>
      )}
    </main>
  );
}
