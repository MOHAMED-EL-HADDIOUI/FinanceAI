# Security Validation V4 (tested)
- Unauthorized doc access: 401 without token, 403 USER delete (test_api).
- Cross-user conversations: user_id checked in chat/conversation endpoints.
- RBAC bypass: require_role on delete/upload/admin.
- JWT: HS256 signed, invalid -> 401.
- Secrets: env only, .env.example no keys, diagnostics never expose keys.
- Prompt injection: evidence untrusted/bounded, extractive no tool execution, injection questions in dataset (abstain expected).
- Citation fabrication: validate_citations rejects invented ids (test_v2).
- Malicious upload: ext/size/checksum/empty/scanned rejection.
- Audit: login/upload/chat/delete/reindex logged.
Limitations: dev SECRET_KEY, no rate limiting, no CSRF (token API), local JWT not Keycloak, no compliance claim. Demo/synthetic data only.
