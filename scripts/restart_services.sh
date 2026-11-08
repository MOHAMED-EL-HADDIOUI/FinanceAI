pkill -f "uvicorn app.main" 2>/dev/null; pkill -f "next start" 2>/dev/null
sleep 2
bash /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/scripts/staging_uvicorn.sh > /tmp/uv.log 2>&1 &
sleep 10
cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/frontend
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8001
nohup npx next start -p 3001 > /tmp/financeai-next.log 2>&1 &
for i in 1 2 3 4 5 6 7 8 9 10; do sleep 4; curl -s -o /dev/null -w "%{http_code}\n" http://localhost:3001/ | grep -q 200 && break; done
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:3001/
