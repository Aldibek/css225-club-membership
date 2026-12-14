import re

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import InputModel
from app.schemas.user import UserRead


class RegisterRequest(InputModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = re.sub(r"\s+", " ", value)
        if any(ch in value for ch in "<>"):
            raise ValueError("must not contain < or >")
        return value

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            raise ValueError("must contain at least one letter and one digit")
        return value


class LoginRequest(InputModel):
    # Plain string on purpose: login only compares with stored e-mails, it never sends mail.
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead
