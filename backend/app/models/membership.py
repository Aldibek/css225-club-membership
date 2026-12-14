import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._types import TimestampMixin, pg_enum

if TYPE_CHECKING:
    from app.models.club import Club
    from app.models.user import User


class MembershipStatus(enum.StrEnum):
    PENDING = "pending"  # application waiting for the leader's decision
    APPROVED = "approved"  # active member
    REJECTED = "rejected"  # leader declined the application
    CANCELLED = "cancelled"  # applicant withdrew a pending application
    LEFT = "left"  # member left the club
    REMOVED = "removed"  # leader removed the member


ACTIVE_STATUSES = (MembershipStatus.PENDING, MembershipStatus.APPROVED)


class Membership(TimestampMixin, Base):
    """One row = one application. Approved applications are memberships.

    Finished rows (rejected / cancelled / left / removed) stay as history, so a user may
    apply again later. The partial unique index guarantees at most ONE active
    (pending or approved) row per user and club, even under concurrent requests.
    """

    __tablename__ = "memberships"
    __table_args__ = (
        Index(
            "uq_memberships_active_user_club",
            "user_id",
            "club_id",
            unique=True,
            postgresql_where=text("status IN ('pending', 'approved')"),
        ),
        Index("ix_memberships_club_status", "club_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    club_id: Mapped[int] = mapped_column(ForeignKey("clubs.id", ondelete="CASCADE"))
    status: Mapped[MembershipStatus] = mapped_column(
        pg_enum(MembershipStatus, "membership_status"),
        default=MembershipStatus.PENDING,
        server_default="pending",
    )
    message: Mapped[str | None] = mapped_column(String(500))
    decided_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="memberships", foreign_keys=[user_id])
    club: Mapped["Club"] = relationship(back_populates="memberships")
    decided_by: Mapped["User | None"] = relationship(foreign_keys=[decided_by_id])
