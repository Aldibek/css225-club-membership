from datetime import datetime

from app.models import UserRole
from app.schemas.common import ORMModel


class UserPublic(ORMModel):
    """What other users may see about a person."""

    id: int
    full_name: str


class UserContact(UserPublic):
    """Shown to club leaders (applicants, members) and to the user themselves."""

    email: str


class UserRead(UserContact):
    role: UserRole
    created_at: datetime
