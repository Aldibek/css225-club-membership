"""Load demonstration data (fictional people, test passwords).

    python -m scripts.seed          # adds data only if the database is empty
    python -m scripts.seed --reset  # wipes all tables first

All demo accounts use the password from DEMO_PASSWORD below.
"""

import argparse
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal
from app.models import Club, ClubCategory, Membership, MembershipStatus, User, UserRole

DEMO_PASSWORD = "Demo12345"

USERS = [
    # (email, full name, role)
    ("admin@example.com", "Admin Account", UserRole.ADMIN),
    ("aigerim@example.com", "Aigerim Sadykova", UserRole.STUDENT),
    ("daniyar@example.com", "Daniyar Bekov", UserRole.STUDENT),
    ("madina@example.com", "Madina Akhmetova", UserRole.STUDENT),
    ("arman@example.com", "Arman Nurlanov", UserRole.STUDENT),
    ("zarina@example.com", "Zarina Omarova", UserRole.STUDENT),
    ("timur@example.com", "Timur Seitkali", UserRole.STUDENT),
    ("alina@example.com", "Alina Kim", UserRole.STUDENT),
]

CLUBS = [
    # (name, category, leader email, recruiting, description)
    (
        "Robotics Lab",
        ClubCategory.TECHNOLOGY,
        "aigerim@example.com",
        True,
        "We design, build and program robots for national and international competitions.\n"
        "Weekly build sessions on Wednesdays, beginners welcome — we teach Arduino and Python.",
    ),
    (
        "Debate Society",
        ClubCategory.ACADEMIC,
        "daniyar@example.com",
        True,
        "British Parliamentary debates every Tuesday. Improve your public speaking, critical "
        "thinking and English while preparing for inter-university tournaments.",
    ),
    (
        "Campus Football League",
        ClubCategory.SPORTS,
        "arman@example.com",
        True,
        "Friendly 5v5 and 7v7 matches, a semester league table and a cup final in May. "
        "All levels are welcome; bring sports shoes and good mood.",
    ),
    (
        "Photography Collective",
        ClubCategory.ARTS,
        "madina@example.com",
        True,
        "Photo walks around the city, studio lighting workshops and an end-of-year exhibition. "
        "Phone cameras are absolutely fine.",
    ),
    (
        "Kazakh Culture Club",
        ClubCategory.CULTURE,
        "zarina@example.com",
        True,
        "Celebrating Kazakh traditions: dombyra evenings, Nauryz festival organisation, "
        "language exchange and national cuisine master classes.",
    ),
    (
        "Green Campus Volunteers",
        ClubCategory.VOLUNTEERING,
        "aigerim@example.com",
        True,
        "Tree planting, recycling drives and clean-up days. We partner with local NGOs "
        "and help make our campus more sustainable.",
    ),
    (
        "Chess Club",
        ClubCategory.ACADEMIC,
        "timur@example.com",
        False,
        "Rapid and blitz tournaments, opening theory lessons and analysis of classic games. "
        "Recruitment is closed until the next semester.",
    ),
    (
        "Startup Garage",
        ClubCategory.TECHNOLOGY,
        "daniyar@example.com",
        True,
        "Turn ideas into products: pitch nights, mentor office hours and a demo day. "
        "Looking for developers, designers and future founders.",
    ),
    (
        "Board Games Night",
        ClubCategory.OTHER,
        "alina@example.com",
        True,
        "Catan, Codenames, Mafia and dozens of other games every Friday evening in the "
        "student lounge. Tea and snacks included.",
    ),
]

MEMBERSHIPS = [
    # (user email, club name, status, message)
    (
        "daniyar@example.com",
        "Robotics Lab",
        MembershipStatus.APPROVED,
        "I build drones as a hobby.",
    ),
    ("madina@example.com", "Robotics Lab", MembershipStatus.APPROVED, None),
    (
        "arman@example.com",
        "Robotics Lab",
        MembershipStatus.PENDING,
        "Interested in the competition team!",
    ),
    ("timur@example.com", "Robotics Lab", MembershipStatus.PENDING, "I know C++ and some Python."),
    ("alina@example.com", "Robotics Lab", MembershipStatus.REJECTED, None),
    (
        "aigerim@example.com",
        "Debate Society",
        MembershipStatus.APPROVED,
        "Debated in high school.",
    ),
    (
        "zarina@example.com",
        "Debate Society",
        MembershipStatus.PENDING,
        "Want to improve my English.",
    ),
    ("madina@example.com", "Photography Collective", MembershipStatus.LEFT, None),
    ("alina@example.com", "Photography Collective", MembershipStatus.APPROVED, "I shoot film!"),
    ("timur@example.com", "Campus Football League", MembershipStatus.APPROVED, "Goalkeeper here."),
    ("daniyar@example.com", "Campus Football League", MembershipStatus.APPROVED, None),
    (
        "aigerim@example.com",
        "Kazakh Culture Club",
        MembershipStatus.PENDING,
        "I play the dombyra.",
    ),
    ("arman@example.com", "Startup Garage", MembershipStatus.CANCELLED, None),
    (
        "zarina@example.com",
        "Board Games Night",
        MembershipStatus.APPROVED,
        "Mafia is my favourite.",
    ),
    ("madina@example.com", "Green Campus Volunteers", MembershipStatus.APPROVED, None),
]


def reset(db: Session) -> None:
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    db.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    db.commit()


def seed(db: Session) -> None:
    password_hash = hash_password(DEMO_PASSWORD)
    users = {
        email: User(email=email, full_name=name, role=role, password_hash=password_hash)
        for email, name, role in USERS
    }
    db.add_all(users.values())
    db.flush()

    now = datetime.now(UTC)
    clubs = {}
    for index, (name, category, leader, recruiting, description) in enumerate(CLUBS):
        club = Club(
            name=name,
            category=category,
            description=description,
            is_recruiting=recruiting,
            leader_id=users[leader].id,
            created_at=now - timedelta(days=60 - index * 5),
        )
        clubs[name] = club
    db.add_all(clubs.values())
    db.flush()

    for index, (email, club_name, status, message) in enumerate(MEMBERSHIPS):
        club = clubs[club_name]
        created = now - timedelta(days=20 - index, hours=index)
        decided = status != MembershipStatus.PENDING
        db.add(
            Membership(
                user_id=users[email].id,
                club_id=club.id,
                status=status,
                message=message,
                created_at=created,
                decided_at=created + timedelta(days=1) if decided else None,
                decided_by_id=club.leader_id
                if status in (MembershipStatus.APPROVED, MembershipStatus.REJECTED)
                else None,
            )
        )
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="delete all data before seeding")
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.reset:
            reset(db)
        elif db.scalar(select(func.count(User.id))):
            print("Database already has data; use --reset to recreate demo data.")
            return
        seed(db)
        print(f"Seeded {len(USERS)} users, {len(CLUBS)} clubs, {len(MEMBERSHIPS)} applications.")
        print(f"Demo password for every account: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
