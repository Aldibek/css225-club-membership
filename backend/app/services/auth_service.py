from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotAuthenticatedError
from app.core.security import hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest


def register_user(db: Session, data: RegisterRequest) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise ConflictError("An account with this e-mail already exists.")
    user = User(
        email=data.email, full_name=data.full_name, password_hash=hash_password(data.password)
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two simultaneous registrations with the same e-mail
        db.rollback()
        raise ConflictError("An account with this e-mail already exists.") from None
    db.refresh(user)
    return user


def authenticate(db: Session, data: LoginRequest) -> User:
    user = db.scalar(select(User).where(User.email == data.email))
    # verify_password runs even for unknown e-mails, so timing does not reveal registered accounts.
    if not verify_password(data.password, user.password_hash if user else None) or user is None:
        raise NotAuthenticatedError("Incorrect e-mail or password.")
    return user
