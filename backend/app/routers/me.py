from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.schemas.club import LeaderClubRead
from app.schemas.membership import MyMembershipRead
from app.schemas.user import UserRead
from app.services import club_service, membership_service

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("", response_model=UserRead)
def read_me(user: CurrentUser):
    return user


@router.get("/memberships", response_model=list[MyMembershipRead])
def my_memberships(user: CurrentUser, db: DbSession):
    """All my applications and memberships, newest first (history included)."""
    return membership_service.my_memberships(db, user)


@router.get("/clubs", response_model=list[LeaderClubRead])
def my_led_clubs(user: CurrentUser, db: DbSession):
    """Clubs I lead, with member and pending-application counts."""
    return [
        LeaderClubRead.build(club, approved, pending_count=pending)
        for club, approved, pending in club_service.list_led_clubs(db, user)
    ]
