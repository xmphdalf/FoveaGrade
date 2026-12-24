"""Create sample accounts for trying the app locally (one per role). Safe to run twice.

    python -m app.scripts.seed_demo                      # prompts for one shared password
    DEMO_PASSWORD=... python -m app.scripts.seed_demo    # non-interactive (Docker, CI)

Accounts: admin@demo.example.com, user@demo.example.com, radiologist@demo.example.com.
Refuses to run when ENVIRONMENT=production.
"""

import getpass
import os
import sys

from pydantic import ValidationError
from sqlalchemy import inspect

from app.core.config import get_settings
from app.db.session import SessionLocal, engine
from app.schemas.auth import RegisterRequest
from app.services.users import create_user, email_taken

DEMO_ACCOUNTS = [
    ("admin", "admin@demo.example.com", "Demo Admin"),
    ("user", "user@demo.example.com", "Demo User"),
    ("radiologist", "radiologist@demo.example.com", "Dr Demo Radiologist"),
]


def main() -> int:
    if get_settings().environment.lower() == "production":
        print("Refusing to create demo accounts when ENVIRONMENT=production.", file=sys.stderr)
        return 1
    password = os.environ.get("DEMO_PASSWORD") or getpass.getpass(
        "Password for all demo accounts: "
    )
    try:
        RegisterRequest(email="check@example.com", full_name="Check", password=password)
    except ValidationError:
        print("Password needs at least 8 characters with a letter and a number.", file=sys.stderr)
        return 1

    if not inspect(engine).has_table("users"):
        print("The database has no tables yet. Run `alembic upgrade head` first.", file=sys.stderr)
        return 1
    with SessionLocal() as db:
        for role, email, name in DEMO_ACCOUNTS:
            if email_taken(db, email):
                print(f"exists   {role:12s} {email}")
                continue
            create_user(db, email=email, full_name=name, password=password, role=role)
            print(f"created  {role:12s} {email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
