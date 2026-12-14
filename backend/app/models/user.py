import enum
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._types import TimestampMixin, pg_enum

if TYPE_CHECKING:
    from app.models.club import Club
    from app.models.membership import Membership


class UserRole(enum.StrEnum):
    STUDENT = "student"
    ADMIN = "admin"


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        pg_enum(UserRole, "user_role"), default=UserRole.STUDENT, server_default="student"
    )

    led_clubs: Mapped[list["Club"]] = relationship(back_populates="leader")
    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="user", foreign_keys="Membership.user_id"
    )

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN
