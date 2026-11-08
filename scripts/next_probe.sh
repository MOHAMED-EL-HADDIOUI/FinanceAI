cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/frontend
node -e "console.log('cwd='+process.cwd())"
ls .next/BUILD_ID && echo build-id-present
node node_modules/next/dist/bin/next start -p 3001 > /tmp/next-direct2.log 2>&1 &
sleep 30
tail -4 /tmp/next-direct2.log
ss -ltn | grep 3001
curl -s -o /dev/null -w "documents:%{http_code}\n" http://localhost:3001/documents
curl -s -o /dev/null -w "login:%{http_code}\n" http://localhost:3001/login
