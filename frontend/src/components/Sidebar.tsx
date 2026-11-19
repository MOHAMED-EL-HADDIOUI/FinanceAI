"use client";
import Link from "next/link";
import { useState } from "react";
import { LOGO_SRC, LOGO_ALT } from "../lib/logo";
import { ThemeToggle } from "./ThemeToggle";

const NAV = [["/", "Home / Chat"], ["/about", "About"], ["/features", "Features"], ["/contact", "Contact"], ["/login", "Login"], ["/register", "Register"], ["/admin/review", "Review Queue"], ["/admin/activity", "Activity"], ["/profile/activity", "My Activity"], ["/documents", "Documents"], ["/search", "Advanced Search"], ["/analytics", "Analytics"]];

export function Sidebar() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button className="hamburger" aria-expanded={open} aria-controls="sidebar" aria-label="Toggle navigation" onClick={() => setOpen(!open)} style={{ display: "none" }}>☰</button>
      <aside className={`sidebar${open ? " open" : ""}`} id="sidebar" aria-label="Primary">
        <Link href="/" aria-label="FinanceAI home" style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <img src={LOGO_SRC} alt={LOGO_ALT} width={34} height={34} style={{ borderRadius: 8 }} />
          <h2 style={{ margin: 0 }}>FinanceAI</h2>
        </Link>
        <p style={{ color: "#94A3B8", fontSize: 13 }}>Public Finance Knowledge</p>
        {NAV.map(([href, label]) => <Link key={href} href={href} onClick={() => setOpen(false)}>{label}</Link>)}
        <div style={{ marginTop: "auto", paddingTop: 16, borderTop: "1px solid var(--border)" }}>
          <ThemeToggle />
        </div>
        <span className="badge badge-demo">DEMO MODE</span>
      </aside>
    </>
  );
}
