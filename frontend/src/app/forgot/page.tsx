"use client";

import { useState } from "react";
import { API } from "@/lib/config";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import styles from "./page.module.css";

export default function Forgot() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setMsg("");
    
    try {
      const r = await fetch(API + "/api/v1/auth/forgot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email })
      });
      
      if (r.ok) {
        setSuccess(true);
        setMsg("Password reset instructions sent! Check your inbox.");
      } else {
        setSuccess(false);
        setMsg("Failed to send reset email. Please try again.");
      }
    } catch {
      setSuccess(false);
      setMsg("Connection error. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className={styles.container}>
      <div className={styles.content}>
        <div className={styles.header}>
          <div className={styles.iconWrapper}>
            <span className={styles.icon}>🔐</span>
          </div>
          <h1 className={styles.title}>Forgot your password?</h1>
          <p className={styles.subtitle}>
            No worries! Enter your email address and we'll send you instructions to reset your password.
          </p>
        </div>

        <Card variant="elevated" padding="xl">
          <form onSubmit={submit} className={styles.form}>
            <Input
              id="email"
              type="email"
              label="Email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
              autoFocus
            />

            <Button
              type="submit"
              variant="primary"
              size="lg"
              fullWidth
              loading={loading}
              disabled={loading || !email}
            >
              {loading ? "Sending..." : "Send reset instructions"}
            </Button>

            {msg && (
              <div className={success ? styles.successMessage : styles.errorMessage} role="alert">
                {msg}
              </div>
            )}
          </form>
        </Card>

        <div className={styles.footer}>
          <a href="/login" className={styles.backLink}>
            ← Back to login
          </a>
          <span className={styles.separator}>·</span>
          <a href="/register" className={styles.signupLink}>
            Create an account
          </a>
        </div>

        {success && (
          <Card variant="outlined" padding="md" className={styles.infoCard}>
            <div className={styles.infoContent}>
              <div className={styles.infoIcon}>ℹ️</div>
              <div className={styles.infoText}>
                <strong>What's next?</strong>
                <p>Check your email for a password reset link. The link will expire in 1 hour.</p>
              </div>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
