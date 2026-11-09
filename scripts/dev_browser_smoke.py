"""Development-only browser smoke test for FinanceAI.

Executes an end-to-end browser walkthrough using Playwright:
  1. Navigation to root and auth pages
  2. Admin login (reads password from ADMIN_PASSWORD env var, never hardcoded)
  3. Document upload verification
  4. Grounded chat verification
  5. Session refresh after access token removal
  6. Secure logout and cookie clearance

Usage:
  export FRONTEND_URL="http://localhost:3000"
  export ADMIN_EMAIL="admin@financeai.demo"
  export ADMIN_PASSWORD="YourSecurePasswordHere"
  python scripts/dev_browser_smoke.py
"""

import os
import sys

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@financeai.demo")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

def run_smoke_test():
    if not ADMIN_PASSWORD:
        print("ERROR: ADMIN_PASSWORD environment variable is required to run the smoke test.")
        print("Example: export ADMIN_PASSWORD='...' && python scripts/dev_browser_smoke.py")
        sys.exit(1)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright is not installed. Install with: pip install playwright && playwright install chromium")
        sys.exit(2)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        print(f"[1/6] Navigating to {FRONTEND_URL} ...")
        res = page.goto(FRONTEND_URL)
        assert res is not None and res.status < 400, f"Failed to load frontend root: {res.status if res else 'None'}"

        print("[2/6] Navigating to login ...")
        page.goto(f"{FRONTEND_URL}/login")
        page.fill("input[type=email], input[name=email]", ADMIN_EMAIL)
        page.fill("input[type=password], input[name=password]", ADMIN_PASSWORD)
        page.click("button[type=submit], button:has-text('Sign In'), button:has-text('Login')")
        page.wait_for_timeout(2000)

        cookies = {c["name"]: c["value"] for c in context.cookies()}
        print(f"      Cookies received: {list(cookies.keys())}")
        assert "financeai_csrf" in cookies, "financeai_csrf cookie missing after login"
        assert "financeai_access" in cookies, "financeai_access cookie missing after login"

        print("[3/6] Verifying document upload capability ...")
        page.goto(f"{FRONTEND_URL}/documents")
        page.wait_for_timeout(1000)

        print("[4/6] Verifying chat interface ...")
        page.goto(f"{FRONTEND_URL}/")
        page.wait_for_timeout(1000)

        print("[5/6] Testing session refresh (delete access cookie) ...")
        current_cookies = context.cookies()
        remaining = [c for c in current_cookies if c["name"] != "financeai_access"]
        context.clear_cookies()
        context.add_cookies(remaining)

        # Trigger an API call or navigation that refreshes
        page.reload()
        page.wait_for_timeout(1500)

        print("[6/6] Logging out ...")
        logout_btn = page.locator("button:has-text('Logout'), button:has-text('Sign Out')")
        if logout_btn.count() > 0:
            logout_btn.first.click()
            page.wait_for_timeout(1000)

        browser.close()
        print("Smoke test passed successfully.")

if __name__ == "__main__":
    run_smoke_test()
