from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_token_payload
from app.core import errors
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models import RevokedToken, User
from app.models.entities import RoleName
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.users import create_user, email_taken

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    """FR-01. Public registration always creates a regular User; admins create other roles."""
    if email_taken(db, body.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    user = create_user(
        db,
        email=body.email,
        full_name=body.full_name,
        password=body.password,
        phone=body.phone,
        role=RoleName.USER,
    )
    return UserOut.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    """FR-02/03/04. One login for every role; the token carries the role."""
    user = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, errors.INVALID_CREDENTIALS)
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, errors.ACCOUNT_INACTIVE)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    token, expires_at = create_access_token(user.id, user.role_name)
    return TokenResponse(
        access_token=token, expires_at=expires_at, user=UserOut.model_validate(user)
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: dict = Depends(get_token_payload), db: Session = Depends(get_db)):
    """FR-05. Revokes the current token so it cannot be reused."""
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    now = datetime.now(timezone.utc)
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))  # housekeeping
    db.merge(RevokedToken(jti=payload["jti"], expires_at=expires_at))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
