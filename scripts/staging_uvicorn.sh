#!/bin/bash
cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend
set -a
. /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/.env
set +a
export DATABASE_URL=postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging
export EMBEDDING_PROVIDER=nvidia LLM_PROVIDER=nvidia REDIS_URL=redis://localhost:6379 ENV=staging SEED_DEMO=true
export PYTHONPATH=/mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend
nohup python3 -m uvicorn app.main:app --app-dir . --host 127.0.0.1 --port 8001 > /tmp/financeai-uvicorn.log 2>&1 &
echo $! > /tmp/financeai-uvicorn.pid
sleep 12
curl -s http://127.0.0.1:8001/health; echo
curl -s http://127.0.0.1:8001/ready | head -c 400; echo
# login flow over HTTP
python3 - <<'PY'
import urllib.request, json
req = urllib.request.Request("http://127.0.0.1:8001/api/v1/auth/session",
    data=json.dumps({"email":"admin@financeai.demo","password":"Admin123!"}).encode(),
    headers={"Content-Type":"application/json"})
r = urllib.request.urlopen(req)
body = json.loads(r.read())
print("login", r.status, "role", body.get("role"), "token_len", len(body.get("access_token","")))
PY
