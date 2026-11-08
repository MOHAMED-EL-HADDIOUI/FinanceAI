"use client";
import Link from "next/link";
import { useState } from "react";

const NAV = [["/", "Home / Chat"], ["/about", "About"], ["/features", "Features"], ["/contact", "Contact"], ["/login", "Login"], ["/register", "Register"], ["/admin/review", "Review Queue"], ["/admin/activity", "Activity"], ["/profile/activity", "My Activity"], ["/documents", "Documents"]];

export function Sidebar() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button className="hamburger" aria-expanded={open} aria-controls="sidebar" aria-label="Toggle navigation" onClick={() => setOpen(!open)} style={{ display: "none" }}>☰</button>
      <aside className={`sidebar${open ? " open" : ""}`} id="sidebar" aria-label="Primary">
        <h2>FinanceAI</h2>
        <p style={{ color: "#94A3B8", fontSize: 13 }}>Public Finance Knowledge</p>
        {NAV.map(([href, label]) => <Link key={href} href={href} onClick={() => setOpen(false)}>{label}</Link>)}
        <span className="badge badge-demo">DEMO MODE</span>
      </aside>
    </>
  );
}
