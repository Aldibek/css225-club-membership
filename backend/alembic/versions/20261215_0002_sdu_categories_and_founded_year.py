"""sdu categories and founded year

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-15 14:19:18.113321

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


NEW = (
    "creative",
    "music_performance",
    "special_interest",
    "research",
    "leadership",
    "debate",
    "charity",
    "sports",
    "other",
)
OLD = ("academic", "technology", "sports", "arts", "culture", "volunteering", "other")

# old category -> SDU Life category (and back)
UP_MAP = {
    "academic": "research",
    "technology": "special_interest",
    "arts": "creative",
    "culture": "creative",
    "volunteering": "charity",
}
DOWN_MAP = {
    "research": "academic",
    "special_interest": "technology",
    "creative": "arts",
    "music_performance": "arts",
    "leadership": "other",
    "debate": "academic",
    "charity": "volunteering",
}


def _retype(values: tuple[str, ...], mapping: dict[str, str]) -> None:
    """Swap the club_category enum: text -> remap values -> new enum type."""
    op.execute("ALTER TABLE clubs ALTER COLUMN category TYPE text")
    op.execute("DROP TYPE club_category")
    sa.Enum(*values, name="club_category").create(op.get_bind())
    cases = " ".join(f"WHEN '{old}' THEN '{new}'" for old, new in mapping.items())
    op.execute(f"UPDATE clubs SET category = CASE category {cases} ELSE category END")
    op.execute(
        "ALTER TABLE clubs ALTER COLUMN category TYPE club_category USING category::club_category"
    )


def upgrade() -> None:
    _retype(NEW, UP_MAP)
    op.add_column("clubs", sa.Column("founded_year", sa.SmallInteger(), nullable=True))
    op.create_check_constraint("founded_year_range", "clubs", "founded_year BETWEEN 1990 AND 2100")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_clubs_founded_year_range"), "clubs", type_="check")
    op.drop_column("clubs", "founded_year")
    _retype(OLD, DOWN_MAP)
