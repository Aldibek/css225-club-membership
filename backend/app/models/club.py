import enum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Index, String, Text, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._types import TimestampMixin, pg_enum

if TYPE_CHECKING:
    from app.models.membership import Membership
    from app.models.user import User


class ClubCategory(enum.StrEnum):
    ACADEMIC = "academic"
    TECHNOLOGY = "technology"
    SPORTS = "sports"
    ARTS = "arts"
    CULTURE = "culture"
    VOLUNTEERING = "volunteering"
    OTHER = "other"


class Club(TimestampMixin, Base):
    __tablename__ = "clubs"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[ClubCategory] = mapped_column(
        pg_enum(ClubCategory, "club_category"), index=True
    )
    is_recruiting: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    leader_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)

    leader: Mapped["User"] = relationship(back_populates="led_clubs")
    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="club", cascade="all, delete-orphan", passive_deletes=True
    )


# Club names are unique regardless of letter case ("Chess Club" == "chess club").
Index("uq_clubs_name_lower", func.lower(Club.name), unique=True)
