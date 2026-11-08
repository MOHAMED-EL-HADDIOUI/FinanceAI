"use client";
import { useState } from "react";
import { t } from "../../i18n/dict";
import { useLocale } from "../../hooks/useLang";

export default function Contact() {
  const { locale } = useLocale();
  const [name, setName] = useState(""); const [email, setEmail] = useState(""); const [subject, setSubject] = useState(""); const [body, setBody] = useState("");
  const [msg, setMsg] = useState(""); const [errors, setErrors] = useState<string[]>([]);
  function submit(e: React.FormEvent) {
    e.preventDefault();
    const errs: string[] = [];
    if (name.trim().length < 2) errs.push("Please enter your name.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errs.push("Please enter a valid email address.");
    if (subject.trim().length < 3) errs.push("Please add a subject.");
    if (body.trim().length < 10) errs.push("Message should be at least 10 characters.");
    setErrors(errs);
    if (errs.length === 0) setMsg("Message recorded (demo mode — no email is sent). Thank you, " + name.split(" ")[0] + "!");
  }
  return (<main>
    <h1>Contact</h1>
    <p style={{ color: "var(--muted)" }}>Independent demonstration project — messages are recorded locally only and never leave this browser.</p>
    <form className="card" onSubmit={submit} noValidate style={{ marginTop: 16, display: "grid", gap: 12 }}>
      <label>Name<input value={name} onChange={e => setName(e.target.value)} placeholder="Your name" required /></label>
      <label>Email<input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" required /></label>
      <label>Subject<input value={subject} onChange={e => setSubject(e.target.value)} placeholder="Question about FinanceAI" required /></label>
      <label>Message<textarea rows={5} value={body} onChange={e => setBody(e.target.value)} placeholder="How can we help?" required /></label>
      {errors.map((x, i) => <p key={i} role="alert" style={{ color: "var(--red)" }}>{x}</p>)}
      {msg && <p role="status" className="badge badge-ok">{msg}</p>}
      <button className="btn-primary" type="submit" style={{ justifySelf: "start" }}>Send message</button>
    </form>
    <section className="card" style={{ marginTop: 16 }}>
      <h2>Project channels</h2>
      <ul>
        <li>Repository: <code>github.com/MOHAMED-EL-HADDIOUI/FinanceAI</code></li>
        <li>Issues/feedback: use the Issues section of the repository.</li>
        <li>Demo accounts are documented in the repository README (demo mode only, synthetic data).</li>
      </ul>
    </section>
  </main>);
}
