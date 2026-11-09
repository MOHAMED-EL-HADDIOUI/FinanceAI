"""Script to deactivate default seeded demo users from existing environments.
Requires an explicit DATABASE_URL environment variable and a --yes flag for execution.
Aborts if deactivating demo users would leave 0 active administrator accounts.

Usage:
    python scripts/purge_demo_users.py --yes
"""
import argparse
import os
import sys
from urllib.parse import urlparse
from sqlalchemy import bindparam, create_engine, text

DEMO_EMAILS = (
    "admin@financeai.demo",
    "manager@financeai.demo",
    "reviewer@financeai.demo",
    "user@financeai.demo",
)

def main():
    parser = argparse.ArgumentParser(description="Deactivate demo users and revoke sessions in database.")
    parser.add_argument("--yes", action="store_true", help="Confirm execution without prompt")
    args = parser.parse_args()

    if not args.yes:
        print("ERROR: Safety flag --yes is required to execute user deactivation.", file=sys.stderr)
        sys.exit(1)

    url = os.getenv("DATABASE_URL")
    if not url or not url.strip():
        print("ERROR: Explicit DATABASE_URL environment variable is required.", file=sys.stderr)
        sys.exit(1)

    parsed = urlparse(url)
    if parsed.scheme.startswith("sqlite"):
        target_display = f"SQLite: {parsed.path or parsed.netloc}"
    else:
        target_display = f"{parsed.scheme}://{parsed.hostname}:{parsed.port or 5432}{parsed.path}"

    print(f"Target Database Host: {target_display}")

    engine = create_engine(url)
    with engine.begin() as conn:
        # Check active remaining admins before deactivation
        stmt_admins = text(
            "SELECT count(*) FROM users "
            "WHERE role = 'ADMIN' "
            "AND email NOT IN :emails "
            "AND (locked_until IS NULL OR locked_until < CURRENT_TIMESTAMP) "
            "AND password_hash NOT LIKE '!%'"
        ).bindparams(bindparam("emails", expanding=True))
        remaining_admins = conn.execute(stmt_admins, {"emails": list(DEMO_EMAILS)}).scalar()

        if (remaining_admins or 0) == 0:
            print(
                "ERROR: Purging demo users would leave 0 active ADMIN users in the database. "
                "Create a real, dedicated administrator account first before purging demo users.",
                file=sys.stderr,
            )
            sys.exit(1)

        # 1. Revoke active sessions using bind parameter
        stmt_sess = text(
            "UPDATE user_sessions SET status = 'revoked', revoked_at = CURRENT_TIMESTAMP "
            "WHERE user_id IN (SELECT id FROM users WHERE email IN :emails) "
            "AND status = 'active'"
        ).bindparams(bindparam("emails", expanding=True))
        res_sess = conn.execute(stmt_sess, {"emails": list(DEMO_EMAILS)})

        # 2. Deactivate demo accounts using bind parameters
        stmt_users = text(
            "UPDATE users SET password_hash = :hash, "
            "locked_until = :lock, failed_attempts = :attempts "
            "WHERE email IN :emails"
        ).bindparams(bindparam("emails", expanding=True))
        res_users = conn.execute(
            stmt_users,
            {
                "hash": "!REVOKED_DEMO_ACCOUNT!",
                "lock": "9999-12-31 23:59:59",
                "attempts": 999,
                "emails": list(DEMO_EMAILS),
            },
        )

        print(
            f"Successfully deactivated {res_users.rowcount} demo user(s) "
            f"and revoked {res_sess.rowcount} active session(s)."
        )

if __name__ == "__main__":
    main()
