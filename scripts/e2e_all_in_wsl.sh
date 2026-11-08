cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/frontend
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8001
( setsid npx next start -p 3001 > /tmp/next-final.log 2>&1 & )
for i in $(seq 1 15); do sleep 3; curl -s -o /dev/null http://localhost:3001/ && break; done
curl -s -o /dev/null -w "frontend:%{http_code}\n" http://localhost:3001/
sleep 2
cd /tmp && FRONT_URL=http://localhost:3001 node e2e_browser.mjs
