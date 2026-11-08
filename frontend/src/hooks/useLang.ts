"use client";
import { useEffect, useState } from "react";
import type { Locale } from "../i18n/dict";
const KEY = "financeai-lang";
export function useLocale() {
  const [locale, setLocale] = useState<Locale>("fr");
  useEffect(() => { const s = localStorage.getItem(KEY); if (s === "ar" || s === "en" || s === "es" || s === "fr") setLocale(s); }, []);
  function change(l: Locale) { setLocale(l); localStorage.setItem(KEY, l); document.documentElement.lang = l; document.documentElement.dir = l === "ar" ? "rtl" : "ltr"; }
  useEffect(() => { document.documentElement.lang = locale; document.documentElement.dir = locale === "ar" ? "rtl" : "ltr"; }, [locale]);
  return { locale, change };
}
