from fastapi import APIRouter, status

from app.core.security import create_access_token
from app.deps import DbSession
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.common import Message
from app.schemas.user import UserRead
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": Message}},
)
def register(data: RegisterRequest, db: DbSession):
    """Create a student account. The password is stored only as an Argon2 hash."""
    return auth_service.register_user(db, data)


@router.post("/login", response_model=TokenResponse, responses={401: {"model": Message}})
def login(data: LoginRequest, db: DbSession):
    """Exchange e-mail + password for a JWT access token (send it as `Authorization: Bearer`)."""
    user = auth_service.authenticate(db, data)
    token, expires_in = create_access_token(user.id)
    return TokenResponse(
        access_token=token, expires_in=expires_in, user=UserRead.model_validate(user)
    )
