"""Create an account from the command line, e.g. the first admin:

    python -m app.scripts.create_user --role admin --email admin@example.com --name "Admin"

You are prompted for the password so it never lands in your shell history.
"""

import argparse
import getpass
import sys

from sqlalchemy import inspect

from app.db.session import SessionLocal, engine
from app.models.entities import RoleName
from app.schemas.auth import RegisterRequest
from app.services.users import create_user, email_taken


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--role", choices=RoleName.ALL, required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match.", file=sys.stderr)
        return 1
    try:
        RegisterRequest(email=args.email, full_name=args.name, password=password)
    except Exception as exc:  # pydantic.ValidationError
        print(exc, file=sys.stderr)
        return 1

    if not inspect(engine).has_table("users"):
        print("The database has no tables yet. Run `alembic upgrade head` first.", file=sys.stderr)
        return 1
    with SessionLocal() as db:
        if email_taken(db, args.email):
            print("An account with this email already exists.", file=sys.stderr)
            return 1
        user = create_user(
            db, email=args.email, full_name=args.name, password=password, role=args.role
        )
        print(f"Created {args.role} account #{user.id} for {user.email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
