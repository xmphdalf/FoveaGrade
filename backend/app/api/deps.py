from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core import errors
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import RevokedToken, User

bearer = HTTPBearer(auto_error=False)


def get_token_payload(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> dict:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, errors.NOT_AUTHENTICATED, {"WWW-Authenticate": "Bearer"}
    )
    if creds is None:
        raise unauthorized
    try:
        payload = decode_access_token(creds.credentials)
    except jwt.PyJWTError:
        raise unauthorized from None
    if db.get(RevokedToken, payload["jti"]) is not None:
        raise unauthorized
    return payload


def get_current_user(
    payload: dict = Depends(get_token_payload), db: Session = Depends(get_db)
) -> User:
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, errors.NOT_AUTHENTICATED)
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, errors.ACCOUNT_INACTIVE)
    return user


def require_roles(*roles: str) -> Callable[..., User]:
    """Dependency factory: `Depends(require_roles("admin"))`."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role_name not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, errors.FORBIDDEN)
        return user

    return checker
