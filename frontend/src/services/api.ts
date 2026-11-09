import { API } from "../lib/config";

export function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)financeai_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const method = (init.method || "GET").toUpperCase();
  const headers = new Headers(init.headers || {});

  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCsrfToken();
    if (csrf && !headers.has("x-csrf-token")) {
      headers.set("x-csrf-token", csrf);
    }
  }

  return fetch(API + path, {
    ...init,
    headers,
    credentials: init.credentials || "include",
  });
}

export async function apiPost(path: string, body: unknown, token?: string, creds: boolean = true) {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = "Bearer " + token;
  const csrf = getCsrfToken();
  if (csrf) headers["x-csrf-token"] = csrf;

  const r = await fetch(API + path, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
    credentials: creds ? "include" : "omit",
  });
  if (!r.ok) throw new Error("Request failed " + r.status);
  return r.json();
}

export async function apiGet(path: string, token?: string) {
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = "Bearer " + token;
  const r = await fetch(API + path, { headers, credentials: "include" });
  if (!r.ok) throw new Error("Request failed " + r.status);
  return r.json();
}

export async function login(email: string, password: string) {
  return apiPost("/api/v1/auth/session", { email, password }, undefined, true);
}

export async function logout() {
  const csrf = getCsrfToken();
  const headers: Record<string, string> = {};
  if (csrf) headers["x-csrf-token"] = csrf;
  const r = await fetch(API + "/api/v1/auth/logout", {
    method: "POST",
    headers,
    credentials: "include",
  });
  return r.ok;
}
