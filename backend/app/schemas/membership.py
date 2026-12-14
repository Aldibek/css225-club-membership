from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models import MembershipStatus
from app.schemas.club import ClubBrief
from app.schemas.common import InputModel, ORMModel
from app.schemas.user import UserContact


class ApplicationCreate(InputModel):
    message: str | None = Field(default=None, max_length=500)


class MembershipRead(ORMModel):
    id: int
    club_id: int
    status: MembershipStatus
    message: str | None
    created_at: datetime
    updated_at: datetime
    decided_at: datetime | None


class ApplicationRead(MembershipRead):
    """An application as the club leader sees it."""

    applicant: UserContact = Field(validation_alias="user")


class MyMembershipRead(MembershipRead):
    """An application/membership as its owner sees it."""

    club: ClubBrief


class MemberRead(BaseModel):
    user_id: int
    full_name: str
    email: str | None = Field(default=None, description="Visible to the club leader and admins")
    role: Literal["leader", "member"]
    joined_at: datetime
    membership_id: int | None = None
