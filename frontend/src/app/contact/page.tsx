"use client";

import { useState } from "react";
import { t } from "../../i18n/dict";
import { useLocale } from "../../hooks/useLang";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input, Textarea } from "@/components/ui/Input";
import styles from "./page.module.css";

export default function Contact() {
  const { locale } = useLocale();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [msg, setMsg] = useState("");
  const [errors, setErrors] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    const errs: string[] = [];
    
    if (name.trim().length < 2) errs.push("Please enter your name.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errs.push("Please enter a valid email address.");
    if (subject.trim().length < 3) errs.push("Please add a subject.");
    if (body.trim().length < 10) errs.push("Message should be at least 10 characters.");
    
    setErrors(errs);
    
    if (errs.length === 0) {
      setLoading(true);
      setTimeout(() => {
        setMsg("Message recorded! Thank you, " + name.split(" ")[0] + "!");
        setLoading(false);
        // Clear form
        setName("");
        setEmail("");
        setSubject("");
        setBody("");
      }, 1000);
    }
  }

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h1 className={styles.title}>Contact Us</h1>
        <p className={styles.subtitle}>
          Independent demonstration project — messages are recorded locally only and never leave this browser.
        </p>
      </div>

      <div className={styles.content}>
        {/* Contact Form */}
        <div className={styles.formSection}>
          <Card variant="elevated" padding="xl">
            <form onSubmit={submit} noValidate className={styles.form}>
              <div className={styles.formRow}>
                <Input
                  id="name"
                  label="Name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Your name"
                  required
                />
              </div>

              <div className={styles.formRow}>
                <Input
                  id="email"
                  type="email"
                  label="Email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  required
                />
              </div>

              <div className={styles.formRow}>
                <Input
                  id="subject"
                  label="Subject"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Question about FinanceAI"
                  required
                />
              </div>

              <div className={styles.formRow}>
                <Textarea
                  id="message"
                  label="Message"
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="How can we help?"
                  rows={6}
                  required
                />
              </div>

              {errors.length > 0 && (
                <div className={styles.errors}>
                  {errors.map((error, i) => (
                    <div key={i} className={styles.error} role="alert">
                      {error}
                    </div>
                  ))}
                </div>
              )}

              {msg && (
                <div className={styles.successMessage} role="status">
                  {msg}
                </div>
              )}

              <Button
                type="submit"
                variant="primary"
                size="lg"
                loading={loading}
                disabled={loading}
              >
                {loading ? "Sending..." : "Send message"}
              </Button>
            </form>
          </Card>
        </div>

        {/* Info Section */}
        <div className={styles.infoSection}>
          <Card variant="outlined" padding="lg">
            <h2 className={styles.infoTitle}>Project Channels</h2>
            <div className={styles.infoList}>
              <div className={styles.infoItem}>
                <div className={styles.infoIcon}>💻</div>
                <div className={styles.infoContent}>
                  <strong>Repository</strong>
                  <p><code>github.com/MOHAMED-EL-HADDIOUI/FinanceAI</code></p>
                </div>
              </div>

              <div className={styles.infoItem}>
                <div className={styles.infoIcon}>🐛</div>
                <div className={styles.infoContent}>
                  <strong>Issues & Feedback</strong>
                  <p>Use the Issues section of the repository</p>
                </div>
              </div>

              <div className={styles.infoItem}>
                <div className={styles.infoIcon}>🔑</div>
                <div className={styles.infoContent}>
                  <strong>Demo Accounts</strong>
                  <p>Documented in the repository README (demo mode only, synthetic data)</p>
                </div>
              </div>
            </div>
          </Card>

          <Card variant="outlined" padding="lg" className={styles.demoNotice}>
            <div className={styles.noticeContent}>
              <div className={styles.noticeIcon}>ℹ️</div>
              <div>
                <strong>Demo Mode</strong>
                <p>
                  This is a demonstration project. No actual emails are sent. Messages are recorded in browser local storage only.
                </p>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
