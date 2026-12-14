"""The club-membership workflow.

    (none) --apply--> PENDING --approve (leader)--> APPROVED --leave (member)--> LEFT
                         |                              `--remove (leader)--> REMOVED
                         |--reject (leader)--> REJECTED
                         `--cancel (applicant)--> CANCELLED

Rows that are PENDING or APPROVED are "active"; a partial unique index allows only one
active row per (user, club). Finished rows are kept as history, so users can re-apply.
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.models import ACTIVE_STATUSES, Club, Membership, MembershipStatus, User
from app.schemas.membership import MemberRead
from app.services.club_service import get_club
from app.services.permissions import can_manage_club, ensure_can_manage_club

_ACTIVE_CONFLICT = {
    MembershipStatus.PENDING: "You already have a pending application to this club.",
    MembershipStatus.APPROVED: "You are already a member of this club.",
}


def _now() -> datetime:
    return datetime.now(UTC)


def active_membership(db: Session, user_id: int, club_id: int) -> Membership | None:
    return db.scalar(
        select(Membership).where(
            Membership.user_id == user_id,
            Membership.club_id == club_id,
            Membership.status.in_(ACTIVE_STATUSES),
        )
    )


def apply(db: Session, user: User, club_id: int, message: str | None) -> Membership:
    club = get_club(db, club_id)
    if club.leader_id == user.id:
        raise BadRequestError("You lead this club, so you cannot apply to it.")
    if not club.is_recruiting:
        raise BadRequestError("This club is not accepting applications right now.")
    existing = active_membership(db, user.id, club.id)
    if existing is not None:
        raise ConflictError(_ACTIVE_CONFLICT[existing.status])

    membership = Membership(user_id=user.id, club_id=club.id, message=message or None)
    db.add(membership)
    try:
        db.commit()
    except IntegrityError:  # a concurrent request created an active row first
        db.rollback()
        raise ConflictError("You already have an active application or membership.") from None
    db.refresh(membership)
    return membership


def _get_locked(db: Session, membership_id: int) -> Membership:
    """Load a membership row with SELECT ... FOR UPDATE so two decisions cannot race."""
    membership = db.scalar(
        select(Membership).where(Membership.id == membership_id).with_for_update()
    )
    if membership is None:
        raise NotFoundError("Application not found.")
    return membership


def list_applications(
    db: Session, user: User, club_id: int, status: MembershipStatus | None
) -> list[Membership]:
    club = get_club(db, club_id)
    ensure_can_manage_club(user, club)
    query = (
        select(Membership)
        .options(joinedload(Membership.user))
        .where(Membership.club_id == club.id)
        .order_by(Membership.created_at.desc(), Membership.id.desc())
    )
    if status is not None:
        query = query.where(Membership.status == status)
    return list(db.scalars(query))


def decide(db: Session, user: User, membership_id: int, *, approve: bool) -> Membership:
    membership = _get_locked(db, membership_id)
    ensure_can_manage_club(user, db.get(Club, membership.club_id))
    if membership.status != MembershipStatus.PENDING:
        raise ConflictError(f"This application is already {membership.status.value}.")
    membership.status = MembershipStatus.APPROVED if approve else MembershipStatus.REJECTED
    membership.decided_by_id = user.id
    membership.decided_at = _now()
    db.commit()
    db.refresh(membership)
    return membership


def cancel(db: Session, user: User, membership_id: int) -> Membership:
    membership = _get_locked(db, membership_id)
    if membership.user_id != user.id:
        raise ForbiddenError("You can only cancel your own applications.")
    if membership.status != MembershipStatus.PENDING:
        raise ConflictError(
            f"Only pending applications can be cancelled (this one is {membership.status.value})."
        )
    membership.status = MembershipStatus.CANCELLED
    membership.decided_at = _now()
    db.commit()
    db.refresh(membership)
    return membership


def _approved_locked(db: Session, user_id: int, club_id: int) -> Membership | None:
    return db.scalar(
        select(Membership)
        .where(
            Membership.user_id == user_id,
            Membership.club_id == club_id,
            Membership.status == MembershipStatus.APPROVED,
        )
        .with_for_update()
    )


def leave(db: Session, user: User, club_id: int) -> Membership:
    club = get_club(db, club_id)
    if club.leader_id == user.id:
        raise BadRequestError("The leader cannot leave the club. Delete the club instead.")
    membership = _approved_locked(db, user.id, club.id)
    if membership is None:
        raise ConflictError("You are not a member of this club.")
    membership.status = MembershipStatus.LEFT
    membership.decided_at = _now()
    db.commit()
    db.refresh(membership)
    return membership


def remove_member(db: Session, user: User, club_id: int, member_user_id: int) -> Membership:
    club = get_club(db, club_id)
    ensure_can_manage_club(user, club)
    membership = _approved_locked(db, member_user_id, club.id)
    if membership is None:
        raise NotFoundError("This user is not a member of the club.")
    membership.status = MembershipStatus.REMOVED
    membership.decided_by_id = user.id
    membership.decided_at = _now()
    db.commit()
    db.refresh(membership)
    return membership


def list_members(db: Session, viewer: User, club_id: int) -> list[MemberRead]:
    club = db.scalar(select(Club).options(joinedload(Club.leader)).where(Club.id == club_id))
    if club is None:
        raise NotFoundError("Club not found.")
    show_email = can_manage_club(viewer, club)
    members = [
        MemberRead(
            user_id=club.leader.id,
            full_name=club.leader.full_name,
            email=club.leader.email if show_email else None,
            role="leader",
            joined_at=club.created_at,
        )
    ]
    rows = db.scalars(
        select(Membership)
        .options(joinedload(Membership.user))
        .where(Membership.club_id == club.id, Membership.status == MembershipStatus.APPROVED)
        .order_by(Membership.decided_at, Membership.id)
    )
    for m in rows:
        members.append(
            MemberRead(
                user_id=m.user.id,
                full_name=m.user.full_name,
                email=m.user.email if show_email else None,
                role="member",
                joined_at=m.decided_at or m.created_at,
                membership_id=m.id,
            )
        )
    return members


def my_memberships(db: Session, user: User) -> list[Membership]:
    return list(
        db.scalars(
            select(Membership)
            .options(joinedload(Membership.club))
            .where(Membership.user_id == user.id)
            .order_by(Membership.updated_at.desc(), Membership.id.desc())
        )
    )
