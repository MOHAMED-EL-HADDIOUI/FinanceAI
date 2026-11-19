"use client";

import { useState } from "react";
import { API } from "@/lib/config";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { LOGO_SRC, LOGO_ALT } from "@/lib/logo";
import styles from "./page.module.css";

export default function Register() {
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [agreedToTerms, setAgreedToTerms] = useState(false);

  // Password strength calculation
  const getPasswordStrength = (password: string): { strength: number; label: string; color: string } => {
    if (password.length === 0) return { strength: 0, label: "", color: "" };
    if (password.length < 8) return { strength: 25, label: "Weak", color: "var(--danger-500)" };
    
    let strength = 25;
    if (password.length >= 12) strength += 25;
    if (/[A-Z]/.test(password)) strength += 15;
    if (/[a-z]/.test(password)) strength += 15;
    if (/[0-9]/.test(password)) strength += 10;
    if (/[^A-Za-z0-9]/.test(password)) strength += 10;

    if (strength <= 40) return { strength, label: "Weak", color: "var(--danger-500)" };
    if (strength <= 70) return { strength, label: "Medium", color: "var(--warning-500)" };
    return { strength: 100, label: "Strong", color: "var(--success-500)" };
  };

  const passwordStrength = getPasswordStrength(pw);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    
    if (pw !== confirmPw) {
      setMsg("Passwords do not match");
      setSuccess(false);
      return;
    }

    if (pw.length < 8) {
      setMsg("Password must be at least 8 characters");
      setSuccess(false);
      return;
    }

    if (!agreedToTerms) {
      setMsg("You must agree to the terms and conditions");
      setSuccess(false);
      return;
    }

    setLoading(true);
    setMsg("");
    
    try {
      const r = await fetch(API + "/api/v1/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password: pw })
      });
      
      if (r.ok) {
        setSuccess(true);
        setMsg("Account created successfully! Redirecting to login...");
        setTimeout(() => {
          window.location.href = "/login";
        }, 2000);
      } else {
        setMsg("Registration failed: " + r.status);
        setSuccess(false);
      }
    } catch {
      setMsg("Backend unreachable — is the server running?");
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
          <h1 className={styles.brandTitle}>Join FinanceAI</h1>
          <p className={styles.brandTagline}>
            Start exploring multilingual financial documentation with AI-powered search and evidence-based answers
          </p>
          <div className={styles.benefits}>
            <div className={styles.benefitItem}>
              <div className={styles.checkmark}>✓</div>
              <span>Instant access to financial documentation</span>
            </div>
            <div className={styles.benefitItem}>
              <div className={styles.checkmark}>✓</div>
              <span>Multilingual support (FR, AR, EN, ES)</span>
            </div>
            <div className={styles.benefitItem}>
              <div className={styles.checkmark}>✓</div>
              <span>AI-powered semantic search</span>
            </div>
            <div className={styles.benefitItem}>
              <div className={styles.checkmark}>✓</div>
              <span>Evidence-grounded answers with citations</span>
            </div>
          </div>
        </div>
      </div>

      {/* Right Panel - Registration Form */}
      <div className={styles.rightPanel}>
        <div className={styles.formContainer}>
          <div className={styles.formHeader}>
            <h2 className={styles.formTitle}>Create your account</h2>
            <p className={styles.formSubtitle}>Get started with FinanceAI in seconds</p>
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
                  autoComplete="new-password"
                  helperText="Minimum 8 characters"
                  required
                />
                {pw.length > 0 && (
                  <div className={styles.passwordStrength}>
                    <div className={styles.strengthBar}>
                      <div 
                        className={styles.strengthFill}
                        style={{ 
                          width: `${passwordStrength.strength}%`,
                          backgroundColor: passwordStrength.color
                        }}
                      />
                    </div>
                    <span className={styles.strengthLabel} style={{ color: passwordStrength.color }}>
                      {passwordStrength.label}
                    </span>
                  </div>
                )}
              </div>

              <div className={styles.formGroup}>
                <Input
                  id="confirm-password"
                  type="password"
                  label="Confirm password"
                  value={confirmPw}
                  onChange={(e) => setConfirmPw(e.target.value)}
                  placeholder="••••••••"
                  autoComplete="new-password"
                  required
                />
                {confirmPw.length > 0 && pw !== confirmPw && (
                  <div className={styles.passwordMismatch}>
                    Passwords do not match
                  </div>
                )}
              </div>

              <div className={styles.termsCheckbox}>
                <label className={styles.checkboxLabel}>
                  <input 
                    type="checkbox"
                    checked={agreedToTerms}
                    onChange={(e) => setAgreedToTerms(e.target.checked)}
                    required
                  />
                  <span>
                    I agree to the{" "}
                    <a href="/terms" target="_blank" className={styles.link}>
                      Terms of Service
                    </a>{" "}
                    and{" "}
                    <a href="/privacy" target="_blank" className={styles.link}>
                      Privacy Policy
                    </a>
                  </span>
                </label>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                fullWidth
                loading={loading}
                disabled={loading || !agreedToTerms}
              >
                {loading ? "Creating account..." : "Create account"}
              </Button>

              {msg && (
                <div className={success ? styles.successMessage : styles.errorMessage} role="alert">
                  {msg}
                </div>
              )}
            </form>
          </Card>

          <div className={styles.formFooter}>
            <p className={styles.loginPrompt}>
              Already have an account?{" "}
              <a href="/login" className={styles.loginLink}>
                Sign in
              </a>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
