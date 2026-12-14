"""Authorization rules in one place. The user always comes from the verified JWT + database."""

from app.core.errors import ForbiddenError
from app.models import Club, User


def can_manage_club(user: User | None, club: Club) -> bool:
    return user is not None and (user.id == club.leader_id or user.is_admin)


def ensure_can_manage_club(user: User, club: Club) -> None:
    if not can_manage_club(user, club):
        raise ForbiddenError("Only the leader of this club can do this.")
