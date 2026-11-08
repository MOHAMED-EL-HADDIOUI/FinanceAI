import { API } from "../lib/config";

export async function apiPost(path: string, body: unknown, token?: string, creds: boolean = false) {
  const r = await fetch(API + path, { method: "POST", headers: { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) }, body: JSON.stringify(body), credentials: creds ? "include" : "omit" });
  if (!r.ok) throw new Error("Request failed " + r.status);
  return r.json();
}
export async function apiGet(path: string, token?: string) {
  const r = await fetch(API + path, { headers: { ...(token ? { Authorization: "Bearer " + token } : {}) } });
  if (!r.ok) throw new Error("Request failed " + r.status);
  return r.json();
}
export async function login(email: string, password: string) {
  // Bearer for SPA + HttpOnly cookies set server-side for refresh
  return apiPost("/api/v1/auth/session", { email, password }, undefined, true);
}
