# V9 Activity Coverage Matrix
| Module | Action | Endpoint | Event | Activity | Audit | Status |
|---|---|---|---|---|---|---|
| auth | login success/fail | POST /auth/session | AUTH_LOGIN_* | yes | yes | INSTRUMENTED/TESTED |
| chat | question/answer | POST /chat/completions | CHAT_QUESTION | yes | yes | INSTRUMENTED/TESTED |
| document | upload | POST /documents | DOCUMENT_UPLOADED | yes(V9) | yes | INSTRUMENTED |
| document | open/preview | GET /documents/{id}/pages | DOCUMENT_OPENED | yes(V9) | no | INSTRUMENTED |
| governance | submit/approve/reject/publish/withdraw | POST /documents/{id}/* | REVIEW_* | yes(V9) | yes | INSTRUMENTED |
| governance | assign/verify | POST assign/verify | REVIEW/SOURCE | yes(V9) | yes | INSTRUMENTED |
| feedback | submit | POST /feedback | FEEDBACK_SUBMITTED | yes(V9) | no | INSTRUMENTED |
| admin | reindex/benchmark | POST /admin/reindex, /evaluation/benchmark | AI_ADMIN | yes(V9) | yes | INSTRUMENTED |
| navigation | page view | POST /activity/page-view + frontend tracker | NAV_PAGE_VIEW | yes | no | INSTRUMENTED |
| search | retrieval search | GET /retrieval/search | SEARCH_SUBMITTED | yes(V9) | no | INSTRUMENTED |
| user mgmt | create/update | (no endpoint) | USER_* | n/a | n/a | NOT_APPLICABLE (no endpoint) |
