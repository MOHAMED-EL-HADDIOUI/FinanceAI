pkill -f "uvicorn app.main"; pkill -f "next start"; sleep 2
cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend
set -a
. /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/.env
set +a
DATABASE_URL=postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging EMBEDDING_PROVIDER=nvidia LLM_PROVIDER=nvidia REDIS_URL=redis://localhost:6379 ENV=staging SEED_DEMO=true CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001 nohup python3 -m uvicorn app.main:app --app-dir . --host 127.0.0.1 --port 8001 > /tmp/uv-session.log 2>&1 &
for i in $(seq 1 12); do sleep 3; curl -s http://127.0.0.1:8001/health && break; done
cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/frontend
NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 node node_modules/next/dist/bin/next start -p 3001 > /tmp/next-session.log 2>&1 &
NPID=$!
for i in $(seq 1 12); do sleep 4; curl -s -o /dev/null http://localhost:3001/ && break; done
curl -s -o /dev/null -w "frontend:%{http_code}\n" http://localhost:3001/
curl -s http://127.0.0.1:8001/health; echo
cp /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/scripts/e2e_browser.mjs /tmp/e2e_browser.mjs
cd /tmp && FRONT_URL=http://localhost:3001 node e2e_browser.mjs
kill $NPID 2>/dev/null
