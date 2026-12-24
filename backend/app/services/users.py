from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Role, User


def get_role(db: Session, name: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if role is None:
        raise RuntimeError(f"Role '{name}' is missing. Run `alembic upgrade head` first.")
    return role


def email_taken(db: Session, email: str) -> bool:
    return db.scalar(select(User.id).where(func.lower(User.email) == email.lower())) is not None


def create_user(
    db: Session, *, email: str, full_name: str, password: str, role: str, phone: str | None = None
) -> User:
    user = User(
        email=email.lower(),
        full_name=full_name.strip(),
        phone=phone,
        password_hash=hash_password(password),
        role=get_role(db, role),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
