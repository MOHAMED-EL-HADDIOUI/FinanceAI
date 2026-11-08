for p in "/documents/" "/documents" "/register" "/login"; do printf "%s " "$p"; curl -s -o /dev/null -w "%{http_code}\n" "http://localhost:3001$p"; done
head -c 300 /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/frontend/.next/server/app/documents/page.js
