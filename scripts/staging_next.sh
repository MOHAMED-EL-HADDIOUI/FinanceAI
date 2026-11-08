cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/frontend
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8001
nohup npx next start -p 3001 > /tmp/financeai-next.log 2>&1 &
sleep 15
pgrep -f "next start" | head -2; ss -ltn | grep 3001 || echo no-listen-3001
curl -v --max-time 8 http://localhost:3001/login 2>&1 | head -8
sleep 3
curl -s -o /dev/null -w "root:%{http_code} " http://localhost:3001/
curl -s -o /dev/null -w "login:%{http_code} " http://localhost:3001/login
curl -s http://localhost:3001/login | grep -o "Login" | head -1
curl -s -o /dev/null -w "docs:%{http_code}\n" http://localhost:3001/documents
kill %1 2>/dev/null; pkill -f "next start" 2>/dev/null; echo done
