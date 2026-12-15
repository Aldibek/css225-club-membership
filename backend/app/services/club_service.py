from sqlalchemy import Select, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.errors import ConflictError, NotFoundError
from app.models import Club, ClubCategory, Membership, MembershipStatus, User
from app.schemas.club import ClubCreate, ClubUpdate
from app.services.permissions import ensure_can_manage_club

CATEGORY_LABELS = {
    ClubCategory.CREATIVE: "Creative",
    ClubCategory.MUSIC_PERFORMANCE: "Music & Performance",
    ClubCategory.SPECIAL_INTEREST: "Special interest",
    ClubCategory.RESEARCH: "Research",
    ClubCategory.LEADERSHIP: "Leadership",
    ClubCategory.DEBATE: "Policy makers & Debate",
    ClubCategory.CHARITY: "Charity",
    ClubCategory.SPORTS: "Sports",
    ClubCategory.OTHER: "Other",
}


def _count_with_status(status: MembershipStatus):
    """Correlated subquery: number of memberships of a club with the given status."""
    return (
        select(func.count(Membership.id))
        .where(Membership.club_id == Club.id, Membership.status == status)
        .correlate(Club)
        .scalar_subquery()
    )


def _approved_count():
    return _count_with_status(MembershipStatus.APPROVED).label("approved_count")


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_clubs(
    db: Session,
    *,
    search: str | None,
    category: ClubCategory | None,
    recruiting: bool | None,
    page: int,
    size: int,
) -> tuple[list[tuple[Club, int]], int]:
    filters = []
    if search:
        pattern = f"%{_escape_like(search)}%"
        filters.append(
            or_(Club.name.ilike(pattern, escape="\\"), Club.description.ilike(pattern, escape="\\"))
        )
    if category is not None:
        filters.append(Club.category == category)
    if recruiting is not None:
        filters.append(Club.is_recruiting.is_(recruiting))

    total = db.scalar(select(func.count(Club.id)).where(*filters)) or 0
    query: Select = (
        select(Club, _approved_count())
        .options(joinedload(Club.leader))
        .where(*filters)
        .order_by(Club.name)
        .offset((page - 1) * size)
        .limit(size)
    )
    rows = [(club, count) for club, count in db.execute(query).all()]
    return rows, total


def get_club(db: Session, club_id: int, *, for_update: bool = False) -> Club:
    query = select(Club).where(Club.id == club_id)
    if for_update:
        query = query.with_for_update()
    club = db.scalar(query)
    if club is None:
        raise NotFoundError("Club not found.")
    return club


def approved_count(db: Session, club_id: int) -> int:
    return (
        db.scalar(
            select(func.count(Membership.id)).where(
                Membership.club_id == club_id, Membership.status == MembershipStatus.APPROVED
            )
        )
        or 0
    )


def _ensure_name_free(db: Session, name: str, exclude_id: int | None = None) -> None:
    query = select(Club.id).where(func.lower(Club.name) == name.lower())
    if exclude_id is not None:
        query = query.where(Club.id != exclude_id)
    if db.scalar(query) is not None:
        raise ConflictError("A club with this name already exists.")


def _commit_or_name_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:  # unique index on lower(name) caught a race
        db.rollback()
        raise ConflictError("A club with this name already exists.") from None


def create_club(db: Session, leader: User, data: ClubCreate) -> Club:
    _ensure_name_free(db, data.name)
    club = Club(**data.model_dump(), leader_id=leader.id)
    db.add(club)
    _commit_or_name_conflict(db)
    db.refresh(club)
    return club


def update_club(db: Session, user: User, club_id: int, data: ClubUpdate) -> Club:
    club = get_club(db, club_id)
    ensure_can_manage_club(user, club)
    changes = data.model_dump(exclude_unset=True)
    if "name" in changes and changes["name"].lower() != club.name.lower():
        _ensure_name_free(db, changes["name"], exclude_id=club.id)
    for field, value in changes.items():
        setattr(club, field, value)
    _commit_or_name_conflict(db)
    db.refresh(club)
    return club


def delete_club(db: Session, user: User, club_id: int) -> None:
    club = get_club(db, club_id)
    ensure_can_manage_club(user, club)
    db.delete(club)  # memberships are removed by ON DELETE CASCADE
    db.commit()


def list_led_clubs(db: Session, leader: User) -> list[tuple[Club, int, int]]:
    query = (
        select(
            Club,
            _approved_count(),
            _count_with_status(MembershipStatus.PENDING).label("pending_count"),
        )
        .options(joinedload(Club.leader))
        .where(Club.leader_id == leader.id)
        .order_by(Club.name)
    )
    return [(club, approved, pending) for club, approved, pending in db.execute(query).all()]
