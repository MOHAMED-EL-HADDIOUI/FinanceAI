"use client";

import { useState } from "react";
import { login } from "@/services/api";

export default function Login() {
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [msg, setMsg] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await login(email, pw);
      setMsg("Logged in successfully (secure cookie set) — go to /");
    } catch {
      setMsg("Login failed: invalid email or password");
    }
  }

  return (
    <main>
      <h1>Login</h1>
      <form onSubmit={submit} className="card">
        <input value={email} onChange={e => setEmail(e.target.value)} placeholder="Email" required />
        <input type="password" value={pw} onChange={e => setPw(e.target.value)} placeholder="Password" required />
        <button className="btn-primary" type="submit">Login</button>
      </form>
      <p>{msg}</p>
      <a href="/register">No account? Register</a> · <a href="/forgot">Forgot password?</a>
    </main>
  );
}
