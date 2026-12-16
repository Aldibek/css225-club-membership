# Student 1: база данных

**Роль из задания:** Database models, relationships, migrations, ERD and database tests.
**Твои MR:** `feature/database` (шаг 2, ревью: Student 2) и `feature/sdu-data` (шаг 5, ревью: Student 3).
**Ты ревьюишь:** `feature/auth-api` (Student 2) и `chore/project-setup` (Student 4).

Общие правила, порядок и шаблон MR — в [README.md](README.md). Начинай, когда смерджен
`chore/project-setup` (там уже есть `backend/requirements*.txt`, `pyproject.toml`, `Makefile`, `.env.example`).

## Твои файлы (больше никто их не меняет)

```
backend/app/core/config.py          настройки из .env
backend/app/db/base.py              Base + naming convention
backend/app/db/session.py           engine, SessionLocal, get_db
backend/app/models/__init__.py
backend/app/models/_types.py        pg_enum, TimestampMixin
backend/app/models/user.py
backend/app/models/club.py
backend/app/models/membership.py
backend/alembic.ini, backend/alembic/env.py, backend/alembic/script.py.mako
backend/alembic/versions/20261215_0001_create_users_clubs_memberships.py
backend/tests/conftest.py           тестовая база и фикстуры (ими пользуется Student 2)
backend/tests/test_database.py      тесты ограничений БД (шаг 5)
backend/scripts/seed.py             демо-данные (шаг 5)
docs/ERD.md                         ER-диаграмма (шаг 5)
```

---

## MR 1 · `feature/database`

### 1. Настройки — `app/core/config.py`
`Settings(BaseSettings)` из `backend/.env` (`env_file = BACKEND_DIR / ".env"`, `extra="ignore"`), `get_settings()` с `@lru_cache`.

| Поле | Тип / по умолчанию |
|---|---|
| `app_name` | `"ClubHub"` |
| `database_url` | `str`, обязательное |
| `test_database_url` | `str \| None` |
| `jwt_secret` | `str`, `min_length=16` |
| `jwt_algorithm` | `"HS256"` |
| `access_token_expire_minutes` | `120`, `> 0` |
| `cors_origins` | `list[str] = []` |
| `vercel` | `str \| None` (Vercel ставит сам) + свойство `on_vercel` |

Валидатор для обоих URL: `postgres://…` и `postgresql://…` → `postgresql+psycopg://…`
(хостинги дают URL без драйвера). Константы `BACKEND_DIR`, `PROJECT_DIR`, `FRONTEND_DIR = PROJECT_DIR / "public"`.

### 2. Подключение — `app/db/`
- `base.py`: `class Base(DeclarativeBase)` с `MetaData(naming_convention=...)`:
  `ix: ix_%(column_0_label)s`, `uq: uq_%(table_name)s_%(column_0_name)s`,
  `ck: ck_%(table_name)s_%(constraint_name)s`, `fk: fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s`,
  `pk: pk_%(table_name)s`. Зачем: стабильные имена ограничений → миграции можно откатывать.
- `session.py`: `create_engine(database_url, pool_pre_ping=True, poolclass=NullPool если on_vercel иначе None,
  connect_args={"prepare_threshold": None})`, `SessionLocal = sessionmaker(autoflush=False, expire_on_commit=False)`,
  генератор `get_db()` (yield сессия, в finally close).

### 3. Модели (SQLAlchemy 2.x, `Mapped[...]`, `mapped_column`)
`_types.py`: `pg_enum(enum_cls, name)` = `Enum(enum_cls, name=name, values_callable=lambda e: [m.value for m in e])`
(в БД хранятся значения в нижнем регистре); `TimestampMixin`: `created_at`, `updated_at` —
`DateTime(timezone=True)`, `server_default=func.now()`, у `updated_at` ещё `onupdate=func.now()`.

**users**
| Колонка | Тип | Ограничения |
|---|---|---|
| id | int | PK |
| email | String(255) | unique, index |
| full_name | String(100) | not null |
| password_hash | String(255) | not null (только хэш Argon2) |
| role | enum `user_role`: `student`, `admin` | default `student` (и server_default) |
| created_at, updated_at | timestamptz | mixin |

Свойство `is_admin` (`role == UserRole.ADMIN`) — им пользуется проверка прав у Student 2.
Связи: `led_clubs` (→ Club.leader), `memberships` (→ Membership.user, `foreign_keys="Membership.user_id"`).

**clubs**
| Колонка | Тип | Ограничения |
|---|---|---|
| id | int | PK |
| name | String(80) | **уникально без учёта регистра**: `Index("uq_clubs_name_lower", func.lower(Club.name), unique=True)` — объявить *после* класса, иначе получится `lower('name')` (строка-константа!) |
| description | Text | not null |
| category | enum `club_category` | index |
| founded_year | SmallInteger | nullable, `CheckConstraint("founded_year BETWEEN 1990 AND 2100", name="founded_year_range")` |
| is_recruiting | Boolean | default True, `server_default=true()` |
| leader_id | FK users.id | **`ondelete="RESTRICT"`**, index |

`ClubCategory(StrEnum)` — категории SDU Life: `creative`, `music_performance`, `special_interest`,
`research`, `leadership`, `debate`, `charity`, `sports`, `other`.
Связи: `leader`, `memberships` (`cascade="all, delete-orphan", passive_deletes=True`).

**memberships** — одна строка = одна заявка; одобренная заявка = членство; завершённые остаются как история.
| Колонка | Тип | Ограничения |
|---|---|---|
| id | int | PK |
| user_id | FK users.id | `ondelete="CASCADE"`, index |
| club_id | FK clubs.id | `ondelete="CASCADE"` |
| status | enum `membership_status`: `pending`, `approved`, `rejected`, `cancelled`, `left`, `removed` | default `pending` |
| message | String(500) | nullable |
| decided_by_id | FK users.id | nullable, `ondelete="SET NULL"` |
| decided_at | timestamptz | nullable |
| created_at, updated_at | | mixin |

Индексы в `__table_args__`:
- **`uq_memberships_active_user_club`**: unique по (`user_id`, `club_id`) с
  `postgresql_where=text("status IN ('pending', 'approved')")` — главное правило темы 9
  («одна активная заявка или членство на пользователя и клуб») держит сама база, даже при одновременных запросах.
- `ix_memberships_club_status` по (`club_id`, `status`).

Экспорт в `models/__init__.py`: `User, UserRole, Club, ClubCategory, Membership, MembershipStatus, ACTIVE_STATUSES`
(`ACTIVE_STATUSES = (PENDING, APPROVED)`).

### 4. Alembic
- `alembic init`, в `env.py` брать URL из `get_settings().database_url`, но если передан `-x db_url=...` — его
  (нужно, чтобы накатить миграции на облачную базу). `target_metadata = Base.metadata`, `compare_type=True`.
- Миграция `20261215_0001_create_users_clubs_memberships.py` (revision `"0001"`): создаёт три enum-типа и три
  таблицы со всеми ограничениями и индексами. **`downgrade()` удаляет таблицы и потом enum-типы**
  (`sa.Enum(name="club_category").drop(op.get_bind())` и т.д.), иначе повторный upgrade упадёт.
- Проверка: `alembic upgrade head` → `alembic downgrade base` → `alembic upgrade head` → `alembic check`
  («No new upgrade operations detected»).

### 5. Тестовая база — `tests/conftest.py`
- URL из `TEST_DATABASE_URL`. **Защита**: если не задан, совпадает с основной базой или имя базы
  не содержит `test` — `pytest.exit(...)`. Так тесты никогда не сотрут рабочие данные.
- Фикстуры: `create_schema` (session, autouse: drop_all + create_all, в конце drop_all);
  `clean_tables` (autouse: после каждого теста `TRUNCATE <все таблицы> RESTART IDENTITY CASCADE`);
  `db` (сессия тестовой базы); `client` (TestClient с подменой `get_db` на тестовую сессию).
- Помощники для Student 2 (сделай их сразу, контракт важен): `PASSWORD = "Secret123"`;
  `register(email="student@example.com", full_name="Test Student") -> dict` (POST /api/auth/register, assert 201);
  `login(email) -> dict` заголовков `{"Authorization": "Bearer ..."}`;
  `user_factory(name) -> headers` (регистрирует `name.lower()@example.com` и логинит);
  `make_club(headers, name="Chess Club", **overrides) -> dict` (описание «We play chess every Friday evening.»,
  категория `research`, assert 201);
  `leader`, `student` (готовые заголовки); `club` (клуб, созданный `leader`).
  Пока API нет, фикстуры с HTTP просто не используются — это нормально.

### План коммитов
1. `Add settings and database session`
2. `Add users, clubs and memberships models`
3. `Enforce one active membership per user and club with a partial unique index`
4. `Add Alembic and the initial migration`
5. `Add isolated PostgreSQL test database fixtures`

### Готово, когда
- `make db && make migrate` создают таблицы; в `psql club_membership -c '\d memberships'` виден частичный индекс.
- upgrade → downgrade → upgrade проходит, `alembic check` чистый, `make lint` чистый.

---

## MR 2 · `feature/sdu-data` (после `feature/clubs-api`)

### 1. Демо-данные — `scripts/seed.py`
`python -m scripts.seed` (только в пустую базу) и `--reset` (TRUNCATE всех таблиц). Пароль всех аккаунтов
`DEMO_PASSWORD = "Demo12345"`; один хэш на всех (Argon2 медленный). `random.Random(225)` — одинаковые данные при каждом запуске.

Клубы — **реальные клубы SDU** с https://life.sdu.edu.kz/ru#clubs (название, год, категория, число участников),
описания пишем своими словами на английском. **Люди вымышленные** (реальных лидеров не используем —
репозиторий публичный, задание требует демо-данные без персональной информации).

| Клуб | Год | Категория | Участников | Лидер (демо) |
|---|---|---|---|---|
| Speaking Club | 2024 | special_interest | 142 | daniyar@example.com |
| Qazaq DC | 2011 | debate | 131 | aigerim@example.com |
| Vision Club | 1998 | leadership | 103 | madina@example.com |
| The League of Volunteers | 2016 | charity | 102 | arman@example.com |
| UNESCO Club | 2019 | leadership | 87 | zarina@example.com |
| Insomnium | 2021 | special_interest | 73 | timur@example.com |
| Demeu | 2022 | charity | 69 | alina@example.com |
| Sana IQ Club | 2004 | research | 58 | dana@example.com |
| INK Club | — | creative | 34* | yerlan@example.com |
| PandUP | — | music_performance | 41* | kamila@example.com |
| GAP | — | special_interest | 27* | nursultan@example.com |
| Student Government | — | leadership | 19*, `is_recruiting=False` | asel@example.com |

`*` — число не публичное, иллюстративное. Плюс `admin@example.com` (role admin).
Участники: ~620 сгенерированных студентов (казахские имена/фамилии, `имя.фамилияN@example.com`).
`member_count` = одобренные + лидер, значит одобренных = число − 1. В Vision Club — только студентки.
Для каждого клуба ещё 1–3 записи истории (left/rejected/cancelled) и 2–5 свежих `pending` у набирающих клубов.

Обязательные сценарии для демо на защите:
- alina — **rejected** в Qazaq DC (может подать снова), approved в Speaking Club;
- aigerim — approved в UNESCO Club, pending в Insomnium;
- arman — pending в Qazaq DC; madina — left из PandUP; yerlan — cancelled в Speaking Club.

Ожидаемый вывод: `Seeded 633 users, 12 clubs, ~960 applications.`

### 2. Тесты ограничений базы — `tests/test_database.py`
Прямо через `db` (ORM, без HTTP), каждая проверка ловит `IntegrityError`:
1. вторая `pending`-заявка того же user/club → ошибка; после `rejected` новая `pending` → можно;
2. `Chess Club` и `chess club` → ошибка уникальности;
3. `founded_year=1980` → ошибка check-ограничения;
4. удаление клуба удаляет его memberships (CASCADE);
5. удаление пользователя-лидера клуба → ошибка (RESTRICT).

### 3. ERD — `docs/ERD.md`
Mermaid `erDiagram` трёх таблиц со связями, таблица ограничений (что, где, зачем) и диаграмма статусов
`pending → approved | rejected | cancelled`, `approved → left | removed`.

### План коммитов
1. `Add demo data based on real SDU clubs`
2. `Add database constraint tests`
3. `Add ER diagram and constraint notes`

### Готово, когда
`make seed` печатает ожидаемые числа; в каталоге Qazaq DC показывает 131 участника; `make test` зелёный.

---

## На защите тебя спросят (готовь ответы)
- Покажи ERD. Почему заявка и членство — одна таблица? (история статусов, повторная подача)
- Как база гарантирует одну активную заявку? Что такое частичный уникальный индекс?
- Почему `clubs.leader_id` — RESTRICT, а `memberships.club_id` — CASCADE?
- Как откатить миграцию и почему downgrade удаляет enum-типы?
- Почему тесты не могут стереть рабочую базу?
- Реальная проблема, которую нашли: индекс сначала получился `lower('name')` (константа) — заметили по DDL.
