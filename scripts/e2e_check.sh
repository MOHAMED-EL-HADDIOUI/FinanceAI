python3 -c "import playwright; print('playwright-py-ok')"
npx --yes playwright --version 2>/dev/null || echo "playwright-cli-missing"
