"""Load demonstration data modelled on real SDU clubs (life.sdu.edu.kz, December 2026).

    python -m scripts.seed          # adds data only if the database is empty
    python -m scripts.seed --reset  # wipes all tables first

Club names, founding years, categories and member counts follow the public SDU Life page.
Descriptions are our own summaries. All PEOPLE are fictional: leaders and members are
generated demo accounts, not the real students who run these clubs.
Every account uses the password DEMO_PASSWORD.
"""

import argparse
import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal
from app.models import Club, ClubCategory, Membership, MembershipStatus, User, UserRole

DEMO_PASSWORD = "Demo12345"
RNG = random.Random(225)  # fixed seed -> the same data on every run
C = ClubCategory
S = MembershipStatus

# Named demo accounts (fictional) used in the defence.
DEMO_USERS = [
    ("admin@example.com", "Admin Account", UserRole.ADMIN),
    ("aigerim@example.com", "Aigerim Sadykova", UserRole.STUDENT),
    ("daniyar@example.com", "Daniyar Bekov", UserRole.STUDENT),
    ("madina@example.com", "Madina Akhmetova", UserRole.STUDENT),
    ("arman@example.com", "Arman Nurlanov", UserRole.STUDENT),
    ("zarina@example.com", "Zarina Omarova", UserRole.STUDENT),
    ("timur@example.com", "Timur Seitkali", UserRole.STUDENT),
    ("alina@example.com", "Alina Kim", UserRole.STUDENT),
    ("dana@example.com", "Dana Ismailova", UserRole.STUDENT),
    ("yerlan@example.com", "Yerlan Zhaksylykov", UserRole.STUDENT),
    ("kamila@example.com", "Kamila Tulegenova", UserRole.STUDENT),
    ("nursultan@example.com", "Nursultan Abenov", UserRole.STUDENT),
    ("asel@example.com", "Asel Mukanova", UserRole.STUDENT),
]

# (name, category, founded, members on SDU Life (None = not public), demo leader, recruiting,
#  description written by us)
CLUBS = [
    (
        "Speaking Club",
        C.SPECIAL_INTEREST,
        2024,
        142,
        "daniyar@example.com",
        True,
        "An English-speaking club where students practise talking freely and sharing ideas with "
        "confidence. Every meeting has a new topic: discussions, language games and small team "
        "projects that build real speaking skills.",
    ),
    (
        "Qazaq DC",
        C.DEBATE,
        2011,
        131,
        "aigerim@example.com",
        True,
        "SDU Qazaq Debate Club — a Kazakh-language debate club founded in 2011 and one of the "
        "largest and most active debate clubs in Kazakhstan, with more than a hundred cups won. "
        "Organiser of the Beimaral Cup and DEMEU CUP tournaments.",
    ),
    (
        "Vision Club",
        C.LEADERSHIP,
        1998,
        103,
        "madina@example.com",
        True,
        "One of the biggest clubs at SDU created for female students. Vision helps members grow "
        "through creative projects, education and charity, and prepares them for leadership.",
    ),
    (
        "The League of Volunteers",
        C.CHARITY,
        2016,
        102,
        "arman@example.com",
        True,
        "A large volunteer community with more than 200 members over the years. The League runs "
        "social projects and charity events on campus and in the city.",
    ),
    (
        "UNESCO Club",
        C.LEADERSHIP,
        2019,
        87,
        "zarina@example.com",
        True,
        "A club about education, science, culture and development. Members promote peace, "
        "tolerance and sustainable development. Official franchise of the Federation of UNESCO "
        "Clubs of Kazakhstan.",
    ),
    (
        "Insomnium",
        C.SPECIAL_INTEREST,
        2021,
        73,
        "timur@example.com",
        True,
        "A community for fans of board games and Dungeons & Dragons. Students train strategy, "
        "logic and creativity, play long campaigns, make new friends and relax after classes.",
    ),
    (
        "Demeu",
        C.CHARITY,
        2022,
        69,
        "alina@example.com",
        True,
        "SDU's volunteer club that supports children with special needs and children from "
        "low-income families. Our goal is care, kindness and a more inclusive society.",
    ),
    (
        "Sana IQ Club",
        C.RESEARCH,
        2004,
        58,
        "dana@example.com",
        True,
        "An intellectual club for curious minds. We train erudition and run university quiz "
        "events such as What? Where? When?, Khamsa, Quiz Please and GOREC.",
    ),
    (
        "INK Club",
        C.CREATIVE,
        None,
        None,
        "yerlan@example.com",
        True,
        "A creative community that brings local and international students together. Organiser "
        "of the New Year Party for International Students and other cultural evenings.",
    ),
    (
        "PandUP",
        C.MUSIC_PERFORMANCE,
        None,
        None,
        "kamila@example.com",
        True,
        "Stage, music and stand-up. PandUP produces The PandUP Show and gives students a place "
        "to perform, host and try themselves in front of an audience.",
    ),
    (
        "GAP",
        C.SPECIAL_INTEREST,
        None,
        None,
        "nursultan@example.com",
        True,
        "Students who like to build things. GAP hosts hands-on events like the Robotics Workshop "
        "and the GAP PREMIA awards night.",
    ),
    (
        "Student Government",
        C.LEADERSHIP,
        None,
        None,
        "asel@example.com",
        False,
        "The student self-government of SDU. It represents students and runs campus-wide events "
        "such as the New Year Quiz and Blind Code. Members are elected, so open applications "
        "are closed.",
    ),
]
# Member counts are not public for the last four clubs: we use small illustrative numbers.
ILLUSTRATIVE_MEMBERS = {"INK Club": 34, "PandUP": 41, "GAP": 27, "Student Government": 19}

# Fixed demo scenarios on top of the generated members: (email, club, status, message).
DEMO_MEMBERSHIPS = [
    ("aigerim@example.com", "UNESCO Club", S.APPROVED, "I want to help with the SDG week."),
    ("aigerim@example.com", "Insomnium", S.PENDING, "Never played DnD, but I really want to try!"),
    ("daniyar@example.com", "Insomnium", S.APPROVED, None),
    ("daniyar@example.com", "Sana IQ Club", S.PENDING, "Played What? Where? When? at school."),
    ("alina@example.com", "Qazaq DC", S.REJECTED, "I would like to start debating in Kazakh."),
    ("alina@example.com", "Speaking Club", S.APPROVED, "Want to improve my IELTS speaking."),
    ("madina@example.com", "The League of Volunteers", S.APPROVED, None),
    ("madina@example.com", "PandUP", S.LEFT, None),
    ("arman@example.com", "Qazaq DC", S.PENDING, "I was a finalist at a school debate cup."),
    ("timur@example.com", "GAP", S.APPROVED, "I build Arduino projects."),
    ("zarina@example.com", "Demeu", S.APPROVED, "I have volunteered at a children's centre."),
    ("dana@example.com", "Vision Club", S.PENDING, "Interested in your leadership school."),
    ("yerlan@example.com", "Speaking Club", S.CANCELLED, None),
]

FIRST_NAMES = [
    "Aibek",
    "Aidana",
    "Aida",
    "Aisulu",
    "Akbota",
    "Akerke",
    "Alikhan",
    "Alisher",
    "Almas",
    "Altynay",
    "Amina",
    "Ansar",
    "Aruzhan",
    "Asylzhan",
    "Ayaulym",
    "Azamat",
    "Balnur",
    "Bauyrzhan",
    "Bekzat",
    "Dariga",
    "Dias",
    "Dilnaz",
    "Diana",
    "Erasyl",
    "Gulnaz",
    "Inkar",
    "Islam",
    "Kamilla",
    "Karina",
    "Kuanysh",
    "Laura",
    "Madiyar",
    "Meruyert",
    "Miras",
    "Moldir",
    "Nazerke",
    "Nurdaulet",
    "Nurlan",
    "Olzhas",
    "Rakhat",
    "Sanzhar",
    "Saule",
    "Sultan",
    "Tamerlan",
    "Togzhan",
    "Tomiris",
    "Ulan",
    "Yerkebulan",
    "Zhanel",
    "Zhansaya",
]
LAST_NAMES = [
    "Abdrakhmanov",
    "Akhmetov",
    "Alimov",
    "Amanov",
    "Baimukhanov",
    "Bekmukhambetov",
    "Dauletov",
    "Dzhaksybekov",
    "Ermekov",
    "Esenov",
    "Ibraimov",
    "Iskakov",
    "Kairatov",
    "Kassymov",
    "Kenzhebekov",
    "Kuanyshev",
    "Mamyrov",
    "Mukhtarov",
    "Nurmagambetov",
    "Omarov",
    "Ospanov",
    "Rakhimov",
    "Sarsenov",
    "Serikov",
    "Suleimenov",
    "Tasbolatov",
    "Temirov",
    "Tokhtarov",
    "Utepov",
    "Zhumabayev",
]
FEMALE_ENDING = {  # female first names (surname gets the -a ending)
    "Aidana",
    "Aida",
    "Aisulu",
    "Akbota",
    "Akerke",
    "Altynay",
    "Amina",
    "Aruzhan",
    "Ayaulym",
    "Balnur",
    "Dariga",
    "Dilnaz",
    "Diana",
    "Gulnaz",
    "Inkar",
    "Kamilla",
    "Karina",
    "Laura",
    "Meruyert",
    "Moldir",
    "Nazerke",
    "Saule",
    "Togzhan",
    "Tomiris",
    "Zhanel",
    "Zhansaya",
}
POOL_SIZE = 620  # generated students who are members of one or more clubs

APPLICATION_MESSAGES = [
    "I saw your stand at the club fair and loved it!",
    "My friends are members and invited me.",
    "I want to meet new people and grow my skills.",
    "I did something similar at school.",
    "Can I join as a first-year student?",
    None,
    None,
]


def reset(db: Session) -> None:
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    db.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    db.commit()


def _generated_students(password_hash: str) -> list[User]:
    users, seen = [], set()
    while len(users) < POOL_SIZE:
        first, last = RNG.choice(FIRST_NAMES), RNG.choice(LAST_NAMES)
        surname = last + "a" if first in FEMALE_ENDING else last
        base = f"{first}.{surname}".lower()
        email = f"{base}{len(users) + 1}@example.com"
        if (first, surname) in seen and RNG.random() < 0.7:
            continue  # keep most names unique
        seen.add((first, surname))
        users.append(User(email=email, full_name=f"{first} {surname}", password_hash=password_hash))
    return users


def seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    password_hash = hash_password(DEMO_PASSWORD)
    demo = {
        email: User(email=email, full_name=name, role=role, password_hash=password_hash)
        for email, name, role in DEMO_USERS
    }
    pool = _generated_students(password_hash)
    db.add_all([*demo.values(), *pool])
    db.flush()

    clubs: dict[str, Club] = {}
    for index, (name, category, founded, _, leader, recruiting, description) in enumerate(CLUBS):
        clubs[name] = Club(
            name=name,
            category=category,
            founded_year=founded,
            description=description,
            is_recruiting=recruiting,
            leader_id=demo[leader].id,
            created_at=now - timedelta(days=200 - index * 3),
        )
    db.add_all(clubs.values())
    db.flush()

    memberships: list[Membership] = []
    taken: set[tuple[int, int]] = set()

    def add(user: User, club: Club, status: S, message: str | None, days_ago: float) -> None:
        created = now - timedelta(days=days_ago)
        decided = None if status == S.PENDING else created + timedelta(days=RNG.uniform(0.2, 3))
        memberships.append(
            Membership(
                user_id=user.id,
                club_id=club.id,
                status=status,
                message=message,
                created_at=created,
                updated_at=decided or created,
                decided_at=decided,
                decided_by_id=club.leader_id
                if status in (S.APPROVED, S.REJECTED, S.REMOVED)
                else None,
            )
        )
        taken.add((user.id, club.id))

    for email, club_name, status, message in DEMO_MEMBERSHIPS:
        add(demo[email], clubs[club_name], status, message, RNG.uniform(3, 40))

    for name, *_ in CLUBS:
        club = clubs[name]
        target = dict((c[0], c[3]) for c in CLUBS)[name] or ILLUSTRATIVE_MEMBERS[name]
        approved_needed = target - 1  # the leader counts as a member
        approved_needed -= sum(
            1 for m in memberships if m.club_id == club.id and m.status == S.APPROVED
        )
        candidates = [u for u in pool if (u.id, club.id) not in taken]
        if name == "Vision Club":  # a club for female students
            candidates = [u for u in candidates if u.full_name.split()[0] in FEMALE_ENDING]
        RNG.shuffle(candidates)
        for user in candidates[:approved_needed]:
            add(user, club, S.APPROVED, RNG.choice(APPLICATION_MESSAGES), RNG.uniform(10, 330))
        rest = candidates[approved_needed:]
        # A little history and a queue of fresh applications for recruiting clubs.
        for user in rest[:3]:
            add(
                user,
                club,
                RNG.choice([S.LEFT, S.REJECTED, S.CANCELLED]),
                None,
                RNG.uniform(20, 200),
            )
        if club.is_recruiting:
            for user in rest[3 : 3 + RNG.randint(2, 5)]:
                add(user, club, S.PENDING, RNG.choice(APPLICATION_MESSAGES), RNG.uniform(0.1, 9))

    db.add_all(memberships)
    db.commit()
    return {"users": len(demo) + len(pool), "clubs": len(clubs), "applications": len(memberships)}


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
        counts = seed(db)
        print(
            f"Seeded {counts['users']} users, {counts['clubs']} clubs, "
            f"{counts['applications']} applications."
        )
        print(f"Demo password for every account: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
