"""Bootstrap script to create or update an administrator account.

Operational Order:
    1. Run `python scripts/create_admin.py --email admin@corp.org` (or set ADMIN_PASSWORD)
       to create a dedicated production administrator account.
    2. Run `python scripts/purge_demo_users.py --yes` to safely deactivate default demo accounts.

Usage:
    # Interactive password prompt:
    python scripts/create_admin.py --email admin@myorg.com

    # Environment variable:
    ADMIN_PASSWORD=SuperSecretPass123! python scripts/create_admin.py --email admin@myorg.com

    # Reset existing user credentials:
    ADMIN_PASSWORD=NewSecretPass123! python scripts/create_admin.py --email admin@myorg.com --reset-password
"""
import argparse
import getpass
import os
import sys
from urllib.parse import urlparse

# Add project root to sys.path so app modules can be loaded
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.models import User
from app.core.security import hash_pw

MIN_PASSWORD_LENGTH = 12

def create_or_update_admin(db_url: str, email: str, password: str, reset_password: bool = False) -> bool:
    if not email or "@" not in email:
        raise ValueError("A valid email address is required.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")

    engine = create_engine(db_url)
    with Session(engine) as session:
        user = session.query(User).filter(User.email == email.strip().lower()).first()
        hashed = hash_pw(password)
        if user:
            if not reset_password:
                raise ValueError(
                    f"User '{user.email}' already exists. Pass --reset-password to overwrite password and unlock."
                )
            user.role = "ADMIN"
            user.password_hash = hashed
            user.locked_until = None
            user.failed_attempts = 0
            session.commit()
            print(f"Updated existing user '{user.email}' to active ADMIN with reset credentials.")
        else:
            user = User(
                email=email.strip().lower(),
                role="ADMIN",
                password_hash=hashed,
                locked_until=None,
                failed_attempts=0,
            )
            session.add(user)
            session.commit()
            print(f"Created new ADMIN user '{user.email}'.")
    return True

def main():
    parser = argparse.ArgumentParser(description="Bootstrap or update an administrator user.")
    parser.add_argument("--email", required=True, help="Administrator email address")
    parser.add_argument("--database-url", default=None, help="Target database URL (defaults to DATABASE_URL env var)")
    parser.add_argument(
        "--reset-password",
        action="store_true",
        help="Reset password and unlock account if user already exists",
    )
    args = parser.parse_args()

    db_url = args.database_url or os.getenv("DATABASE_URL")
    if not db_url:
        print("ERROR: DATABASE_URL must be specified via --database-url or environment variable.", file=sys.stderr)
        sys.exit(1)

    parsed = urlparse(db_url)
    target_display = f"{parsed.scheme}://{parsed.hostname or 'localhost'}:{parsed.port or (5432 if 'postgres' in parsed.scheme else '')}{parsed.path}"
    print(f"Target Database Host: {target_display}")

    password = os.getenv("ADMIN_PASSWORD")
    if not password:
        password = getpass.getpass("Enter administrator password (min 12 chars): ")
        confirm = getpass.getpass("Confirm administrator password: ")
        if password != confirm:
            print("ERROR: Passwords do not match.", file=sys.stderr)
            sys.exit(1)

    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"ERROR: Password must be at least {MIN_PASSWORD_LENGTH} characters long.", file=sys.stderr)
        sys.exit(1)

    try:
        create_or_update_admin(db_url, args.email, password, reset_password=args.reset_password)
        print("Admin bootstrap completed successfully.")
    except Exception as e:
        print(f"ERROR: Failed to bootstrap admin: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
