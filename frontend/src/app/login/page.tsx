"use client";

import { useState } from "react";
import { login } from "@/services/api";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { LOGO_SRC, LOGO_ALT } from "@/lib/logo";
import styles from "./page.module.css";

export default function Login() {
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setMsg("");
    try {
      await login(email, pw);
      setSuccess(true);
      setMsg("Logged in successfully! Redirecting...");
      setTimeout(() => {
        window.location.href = "/";
      }, 1500);
    } catch {
      setMsg("Login failed: invalid email or password");
      setSuccess(false);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className={styles.container}>
      {/* Left Panel - Branding */}
      <div className={styles.leftPanel}>
        <div className={styles.brandingContent}>
          <div className={styles.logoWrapper}>
            <img src={LOGO_SRC} alt={LOGO_ALT} className={styles.logo} />
          </div>
          <h1 className={styles.brandTitle}>FinanceAI</h1>
          <p className={styles.brandTagline}>
            Evidence-based multilingual RAG platform for public finance documentation
          </p>
          <div className={styles.features}>
            <div className={styles.featureItem}>
              <div className={styles.featureIcon}>🔍</div>
              <div className={styles.featureText}>
                <strong>Hybrid Retrieval</strong>
                <p>Semantic + lexical search fusion</p>
              </div>
            </div>
            <div className={styles.featureItem}>
              <div className={styles.featureIcon}>🌍</div>
              <div className={styles.featureText}>
                <strong>Multilingual</strong>
                <p>FR · AR · EN · ES with RTL support</p>
              </div>
            </div>
            <div className={styles.featureItem}>
              <div className={styles.featureIcon}>📊</div>
              <div className={styles.featureText}>
                <strong>Evidence-Grounded</strong>
                <p>Every answer cited with sources</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Right Panel - Login Form */}
      <div className={styles.rightPanel}>
        <div className={styles.formContainer}>
          <div className={styles.formHeader}>
            <h2 className={styles.formTitle}>Welcome back</h2>
            <p className={styles.formSubtitle}>Sign in to your account to continue</p>
          </div>

          <Card variant="elevated" padding="xl">
            <form onSubmit={submit} className={styles.form}>
              <div className={styles.formGroup}>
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
              </div>

              <div className={styles.formGroup}>
                <Input
                  id="password"
                  type="password"
                  label="Password"
                  value={pw}
                  onChange={(e) => setPw(e.target.value)}
                  placeholder="••••••••"
                  autoComplete="current-password"
                  required
                />
              </div>

              <div className={styles.formOptions}>
                <label className={styles.rememberMe}>
                  <input type="checkbox" />
                  <span>Remember me</span>
                </label>
                <a href="/forgot" className={styles.forgotLink}>
                  Forgot password?
                </a>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                fullWidth
                loading={loading}
                disabled={loading}
              >
                {loading ? "Signing in..." : "Sign in"}
              </Button>

              {msg && (
                <div className={success ? styles.successMessage : styles.errorMessage} role="alert">
                  {msg}
                </div>
              )}
            </form>
          </Card>

          <div className={styles.formFooter}>
            <p className={styles.signupPrompt}>
              Don't have an account?{" "}
              <a href="/register" className={styles.signupLink}>
                Sign up
              </a>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
