# Secret Exposure — Rotation Checklist (Phase 2)
**Verified 2026-11-07:** `.env` is **not tracked** by Git (`git ls-files` clean) and **absent from history** (`git log -- .env` empty). `.env.example` contains placeholders only. Frontend build output scanned clean. Keys exist only on this workstation's untracked `.env`. Rotation below is precautionary (assume any shared screenshot/log may have exposed them). Do **not** rewrite Git history without explicit authorization.
## 1. NVIDIA API key
1. Go to build.nvidia.com → API Keys → revoke the exposed key.
2. Generate a new key, set `NVIDIA_API_KEY` in server `.env` only (never commit).
3. Verify: `GET /api/v1/system/diagnostics/nvidia` shows `chat.status=READY` with new model.
4. Confirm old key fails: attempt one embedding call with revoked key (must 401).
## 2. Supabase service-role / secret key
1. Supabase dashboard → Project Settings → API → rotate `service_role` secret.
2. Update `SUPABASE_SECRET_KEY` server-side only.
3. Verify old key returns 401 on REST `/rest/v1/`; new key succeeds.
## 3. Supabase publishable (anon) key
1. Rotate in dashboard if service-role was shared (anon keys are public by design but rotate anyway if they were bundled with secrets).
## 4. Database credentials
1. Supabase → Database → Reset database password.
2. Update `DATABASE_URL` with new password (URL-encode `@` as `%40`).
3. Verify: `psql $DATABASE_URL -c "SELECT 1"`.
## 5. JWT signing secret
1. Generate `openssl rand -hex 32`; set `SECRET_KEY` server-side only (never `NEXT_PUBLIC_*`).
2. Restart backend — all existing tokens invalidate (expected, forces re-login).
3. Verify: old token → 401; fresh login → 200.
## General
- Keep `.env` local, `chmod 600 .env`, never paste keys into issues/logs.
- After rotation, run: `git status` (must not show `.env`), `grep -R "sb_secret" frontend/.next --include="*.js"` (must be empty).
## Owner rotation execution (Phase 5 staging)
Staging was validated against the existing local `.env` keys (NVIDIA READY, 2048-dim). Owner MUST execute rotation BEFORE production:
1. NVIDIA: build.nvidia.com → revoke → new key → set `NVIDIA_API_KEY` server-side only → verify `GET /api/v1/admin/llm-info` health ok.
2. Supabase: dashboard → rotate `service_role` → verify old key 401 on REST.
3. DB: reset database password → update `DATABASE_URL` → `psql SELECT 1`.
4. JWT: `openssl rand -hex 32` → `SECRET_KEY` → restart (forces re-login) → verify old token 401.
5. Post-rotation: re-run `scripts/staging_e2e.sh` + `nvidia_live.py` and attach outputs to the release report.
