import math
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.deps import CurrentUser, DbSession, OptionalUser
from app.models import ClubCategory, MembershipStatus
from app.schemas.club import (
    CategoryOption,
    ClubCreate,
    ClubDetail,
    ClubRead,
    ClubUpdate,
    ViewerInfo,
    ViewerMembership,
)
from app.schemas.common import Message, Page
from app.schemas.membership import (
    ApplicationCreate,
    ApplicationRead,
    MemberRead,
    MembershipRead,
)
from app.services import club_service, membership_service
from app.services.permissions import can_manage_club

router = APIRouter(prefix="/api/clubs", tags=["clubs"])

ERRORS = {
    401: {"model": Message},
    403: {"model": Message},
    404: {"model": Message},
    409: {"model": Message},
}


@router.get("/categories", response_model=list[CategoryOption])
def list_categories():
    return [
        CategoryOption(value=value, label=label)
        for value, label in club_service.CATEGORY_LABELS.items()
    ]


@router.get("", response_model=Page[ClubRead])
def list_clubs(
    db: DbSession,
    search: Annotated[str | None, Query(max_length=100)] = None,
    category: ClubCategory | None = None,
    recruiting: bool | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 12,
):
    """Public club directory with search, category and recruiting filters."""
    rows, total = club_service.list_clubs(
        db,
        search=search.strip() if search else None,
        category=category,
        recruiting=recruiting,
        page=page,
        size=size,
    )
    return Page[ClubRead](
        items=[ClubRead.build(club, count) for club, count in rows],
        total=total,
        page=page,
        size=size,
        pages=max(1, math.ceil(total / size)),
    )


@router.post("", response_model=ClubRead, status_code=status.HTTP_201_CREATED, responses=ERRORS)
def create_club(data: ClubCreate, user: CurrentUser, db: DbSession):
    """Create a club. The creator becomes its leader."""
    club = club_service.create_club(db, user, data)
    return ClubRead.build(club, 0)


@router.get("/{club_id}", response_model=ClubDetail, responses=ERRORS)
def get_club(club_id: int, db: DbSession, user: OptionalUser):
    club = club_service.get_club(db, club_id)
    viewer = ViewerInfo(authenticated=user is not None)
    if user is not None:
        active = membership_service.active_membership(db, user.id, club.id)
        viewer = ViewerInfo(
            authenticated=True,
            is_leader=club.leader_id == user.id,
            can_manage=can_manage_club(user, club),
            membership=ViewerMembership(id=active.id, status=active.status) if active else None,
        )
    return ClubDetail.build(club, club_service.approved_count(db, club.id), viewer=viewer)


@router.patch("/{club_id}", response_model=ClubRead, responses=ERRORS)
def update_club(club_id: int, data: ClubUpdate, user: CurrentUser, db: DbSession):
    """Leader (or admin) only."""
    club = club_service.update_club(db, user, club_id, data)
    return ClubRead.build(club, club_service.approved_count(db, club.id))


@router.delete("/{club_id}", status_code=status.HTTP_204_NO_CONTENT, responses=ERRORS)
def delete_club(club_id: int, user: CurrentUser, db: DbSession):
    """Leader (or admin) only. Deletes the club and its applications."""
    club_service.delete_club(db, user, club_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{club_id}/members", response_model=list[MemberRead], responses=ERRORS)
def list_members(club_id: int, user: CurrentUser, db: DbSession):
    """Leader first, then approved members. E-mails are shown only to the leader/admin."""
    return membership_service.list_members(db, user, club_id)


@router.delete("/{club_id}/members/{user_id}", response_model=MembershipRead, responses=ERRORS)
def remove_member(club_id: int, user_id: int, user: CurrentUser, db: DbSession):
    """Leader (or admin) removes an approved member."""
    return membership_service.remove_member(db, user, club_id, user_id)


@router.post("/{club_id}/leave", response_model=MembershipRead, responses=ERRORS)
def leave_club(club_id: int, user: CurrentUser, db: DbSession):
    return membership_service.leave(db, user, club_id)


@router.post(
    "/{club_id}/applications",
    response_model=MembershipRead,
    status_code=status.HTTP_201_CREATED,
    responses={**ERRORS, 400: {"model": Message}},
)
def apply_to_club(club_id: int, data: ApplicationCreate, user: CurrentUser, db: DbSession):
    """Apply to join. One active application or membership per user and club."""
    return membership_service.apply(db, user, club_id, data.message)


@router.get("/{club_id}/applications", response_model=list[ApplicationRead], responses=ERRORS)
def list_applications(
    club_id: int,
    user: CurrentUser,
    db: DbSession,
    status_filter: Annotated[MembershipStatus | None, Query(alias="status")] = None,
):
    """Leader (or admin) only: applications to this club, optionally filtered by status."""
    return membership_service.list_applications(db, user, club_id, status_filter)
