from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models import Club, ClubCategory, MembershipStatus
from app.schemas.common import InputModel, ORMModel
from app.schemas.user import UserPublic


class ClubCreate(InputModel):
    name: str = Field(min_length=3, max_length=80)
    description: str = Field(min_length=10, max_length=2000)
    category: ClubCategory
    is_recruiting: bool = True


class ClubUpdate(InputModel):
    """PATCH body: send only the fields you want to change."""

    name: str | None = Field(default=None, min_length=3, max_length=80)
    description: str | None = Field(default=None, min_length=10, max_length=2000)
    category: ClubCategory | None = None
    is_recruiting: bool | None = None

    @model_validator(mode="after")
    def no_nulls_and_not_empty(self) -> "ClubUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ClubBrief(ORMModel):
    id: int
    name: str
    category: ClubCategory


class ClubRead(ORMModel):
    id: int
    name: str
    description: str
    category: ClubCategory
    is_recruiting: bool
    leader: UserPublic
    member_count: int = Field(description="Approved members plus the leader")
    created_at: datetime
    updated_at: datetime

    @classmethod
    def build(cls, club: Club, approved_count: int, **extra) -> "ClubRead":
        data = {
            "id": club.id,
            "name": club.name,
            "description": club.description,
            "category": club.category,
            "is_recruiting": club.is_recruiting,
            "leader": UserPublic.model_validate(club.leader),
            "member_count": approved_count + 1,
            "created_at": club.created_at,
            "updated_at": club.updated_at,
            **extra,
        }
        return cls.model_validate(data)


class ViewerMembership(BaseModel):
    id: int
    status: MembershipStatus


class ViewerInfo(BaseModel):
    """How the current user relates to the club; drives which buttons the UI shows."""

    authenticated: bool
    is_leader: bool = False
    can_manage: bool = False
    membership: ViewerMembership | None = None


class ClubDetail(ClubRead):
    viewer: ViewerInfo


class LeaderClubRead(ClubRead):
    pending_count: int


class CategoryOption(BaseModel):
    value: ClubCategory
    label: str
