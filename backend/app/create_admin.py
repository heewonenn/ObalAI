"""Safely create or promote an ObalAi administrator account in PostgreSQL.

Usage:
    python -m app.create_admin --email admin@obalai.kz --password "<strong-password>" --name "Admin"
Or via environment variables OBALAI_ADMIN_EMAIL / OBALAI_ADMIN_PASSWORD.
"""

from __future__ import annotations

import argparse
import os
import sys

from sqlalchemy import select

from .database import SessionLocal
from .models import User
from .security import hash_password


def ensure_admin(email: str, password: str, full_name: str = "ObalAi Admin") -> str:
    clean_email = email.strip().lower()
    if len(password) < 8:
        raise ValueError("Admin password must be at least 8 characters")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == clean_email))
        if user is None:
            user = User(
                email=clean_email,
                password_hash=hash_password(password),
                role="admin",
                full_name=full_name,
                is_active=True,
            )
            db.add(user)
            db.commit()
            return f"Created admin user: {clean_email}"
        user.role = "admin"
        user.password_hash = hash_password(password)
        user.is_active = True
        if full_name:
            user.full_name = full_name
        db.commit()
        return f"Updated existing user to admin: {clean_email}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or promote an ObalAi admin user.")
    parser.add_argument("--email", default=os.getenv("OBALAI_ADMIN_EMAIL"))
    parser.add_argument("--password", default=os.getenv("OBALAI_ADMIN_PASSWORD"))
    parser.add_argument("--name", default="ObalAi Admin")
    args = parser.parse_args()

    if not args.email or not args.password:
        print("Provide --email and --password (or set OBALAI_ADMIN_EMAIL and OBALAI_ADMIN_PASSWORD).", file=sys.stderr)
        return 1

    print(ensure_admin(args.email, args.password, args.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
