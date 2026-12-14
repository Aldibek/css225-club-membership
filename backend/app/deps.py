"""Reusable FastAPI dependencies: DB session and the authenticated user."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import NotAuthenticatedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User

_bearer = HTTPBearer(auto_error=False, description="Paste the access_token from /api/auth/login")

DbSession = Annotated[Session, Depends(get_db)]
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def _user_from_credentials(db: Session, credentials: HTTPAuthorizationCredentials) -> User:
    user_id = decode_access_token(credentials.credentials)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise NotAuthenticatedError("Invalid or expired token. Please log in again.")
    return user


def get_current_user(db: DbSession, credentials: Credentials) -> User:
    if credentials is None:
        raise NotAuthenticatedError("Authentication required.")
    return _user_from_credentials(db, credentials)


def get_optional_user(db: DbSession, credentials: Credentials) -> User | None:
    """For public endpoints that show extra info to logged-in users.

    No token -> anonymous. A token that is present but invalid is still rejected,
    so the frontend notices an expired session.
    """
    if credentials is None:
        return None
    return _user_from_credentials(db, credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
