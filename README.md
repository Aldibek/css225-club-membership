# ClubHub — Student Club Membership

CSS 225 Web Programming Fundamentals · Final project · **Topic 9: Student Club Membership**

**Live demo:** https://css225-club-membership.vercel.app · API docs: https://css225-club-membership.vercel.app/docs

ClubHub is a web application where students discover campus clubs, apply to join them and
track their applications, while club leaders create clubs, review applications, and manage
their members.

| | |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript (ES modules), Fetch API + `async/await`, responsive, light/dark theme |
| Backend | Python 3.12, FastAPI, Pydantic v2, layered into routers / schemas / models / services |
| Database | PostgreSQL 17, SQLAlchemy 2.x, Alembic migrations |
| Security | Registration, login, JWT (HS256), Argon2id password hashing, backend ownership and role checks |
| Quality | 34 automated pytest tests on a separate PostgreSQL test database, ruff linting |

---

## Features

**Everyone**
- Club directory with search (name and description), category filter, a "recruiting only" filter and pagination. Filters are kept in the URL.
- Club page with description, leader, member count and member list (visible after login).

**Students**
- Register, log in, log out.
- Apply to a club with an optional message, withdraw a pending application, leave a club.
- *My clubs* page: current memberships, pending applications, and history (rejected / withdrawn / left / removed).

**Club leaders** (any student who creates a club becomes its leader)
- Create, edit and delete their clubs and open or close recruitment.
- Review applications (filter by status), approve or reject them.
- See members with e-mails, remove members.

**Admin** (seeded account) can manage any club.

## Business rules (enforced on the backend)

1. **Only the leader of a club manages its applications and members.** The check is
   `club.leader_id == current_user.id` (or admin), where `current_user` comes from the verified JWT plus the database, never from the request body.
2. **One active application or membership per user and club.** The service returns 409, and
   a **partial unique index** in PostgreSQL makes duplicates impossible even under concurrent requests.
3. A leader cannot apply to their own club, and nobody can apply while the club is not recruiting (400).
4. Only `pending` applications can be approved, rejected or withdrawn; only `approved` members can leave or be removed. Any other transition returns 409. Rows are locked with `SELECT … FOR UPDATE` during a decision.
5. A user may apply again after being rejected, withdrawing, leaving, or being removed. The history is preserved.
6. Club names are unique without regard to letter case.

See [docs/ERD.md](docs/ERD.md) for the ER diagram, constraints and the status machine.

## Architecture

```
Browser (HTML + CSS + JS modules)
   │  fetch('/api/...')  Authorization: Bearer <JWT>
   ▼
FastAPI routers  ── validate input (Pydantic v2) ── resolve current user (deps.py)
   │
   ▼
Services  ── business rules + permission checks (services/*.py)
   │
   ▼
SQLAlchemy 2.x ORM  ──►  PostgreSQL (constraints, partial unique index, migrations via Alembic)
```

Locally the frontend (`public/`) is served by the same FastAPI server (`StaticFiles`); on Vercel
it is served by the CDN and `/api/*` goes to the Python function. In both cases the browser talks
to the API on the same origin, so CORS is not needed.

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # app, error handlers, security headers, static frontend
│   │   ├── deps.py            # get_db, get_current_user, get_optional_user
│   │   ├── core/              # config (.env), security (Argon2, JWT), domain errors
│   │   ├── db/                # engine, session, declarative base
│   │   ├── models/            # User, Club, Membership (+ enums)
│   │   ├── schemas/           # Pydantic request/response models
│   │   ├── services/          # auth, clubs, memberships, permissions
│   │   └── routers/           # auth, me, clubs, applications
│   ├── alembic/               # migrations
│   ├── tests/                 # pytest suite (separate PostgreSQL DB)
│   ├── scripts/seed.py        # demonstration data
│   ├── requirements*.txt
│   └── .env.example
├── public/                    # static frontend (Vercel serves this folder from its CDN)
│   ├── index.html  club.html  login.html  register.html  my.html  dashboard.html
│   ├── css/styles.css
│   └── js/  api.js  auth.js  ui.js  layout.js  theme.js  pages/*.js
├── docs/ERD.md  docs/DEFENCE.md
├── server.py  requirements.txt  vercel.json   # Vercel deployment
└── Makefile
```

## Getting started

Prerequisites: **Python 3.12+** and **PostgreSQL 14+** running locally.

```bash
git clone <repository-url> clubhub && cd clubhub

# 1. Databases: one for the app, one ONLY for tests
createdb club_membership
createdb club_membership_test

# 2. Python environment
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements-dev.txt

# 3. Configuration: copy and edit (database user/password, JWT secret)
cp backend/.env.example backend/.env
python3 -c "import secrets; print(secrets.token_urlsafe(48))"   # paste as JWT_SECRET

# 4. Schema + demo data
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m scripts.seed --reset

# 5. Run
.venv/bin/uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000> for the app and <http://127.0.0.1:8000/docs> for the interactive API docs.
In Swagger, call `POST /api/auth/login`, copy `access_token` and paste it into **Authorize**.

The Makefile has the same steps: `make install db migrate seed run test`.

### Demo data (based on real SDU clubs)

`scripts/seed.py` loads the clubs shown on [SDU Life](https://life.sdu.edu.kz/ru#clubs):
club names, founding years, SDU categories (Creative, Music & Performance, Special interest,
Research, Leadership, Policy makers & Debate, Charity) and **member counts match the public page**
(for example Speaking Club 142, Qazaq DC 131, Vision Club 103). Descriptions are our own summaries.
Member counts of INK Club, PandUP, GAP and Student Government are not public, so they are illustrative.

**All people are fictional.** The real club leaders are not used; leaders and the ~620 members are
generated demo accounts. The password for every account is **`Demo12345`**.

| E-mail | Role in the demo |
|---|---|
| `aigerim@example.com` | Leader of *Qazaq DC* (pending applications to review); member of *UNESCO Club*; pending in *Insomnium* |
| `daniyar@example.com` | Leader of *Speaking Club*; member of *Insomnium* |
| `alina@example.com` | Leader of *Demeu*; rejected by *Qazaq DC* (can re-apply); member of *Speaking Club* |
| `madina@example.com` | Leader of *Vision Club* |
| `asel@example.com` | Leader of *Student Government* (not recruiting) |
| `admin@example.com` | Admin: can manage every club |

Other leaders: `arman@` (League of Volunteers), `zarina@` (UNESCO Club), `timur@` (Insomnium),
`dana@` (Sana IQ Club), `yerlan@` (INK Club), `kamila@` (PandUP), `nursultan@` (GAP), all `@example.com`.

## Deployment (Vercel)

The app runs on Vercel as one Python function (`server.py` → `backend/app/main.py`) plus static files
from `public/`. The database is a hosted PostgreSQL (Neon, from the Vercel Marketplace).

1. `vercel link`, then add a Neon Postgres database to the project (Storage → Neon). Vercel sets `DATABASE_URL`.
2. Add `JWT_SECRET` in *Project → Settings → Environment Variables*.
3. Create the tables and demo data from your machine (the URL is the Neon connection string):

   ```bash
   cd backend
   .venv/bin/alembic -x db_url="$NEON_DATABASE_URL" upgrade head
   DATABASE_URL="$NEON_DATABASE_URL" .venv/bin/python -m scripts.seed --reset
   ```
4. `vercel --prod`.

`postgres://` URLs are converted to the `postgresql+psycopg://` driver automatically. On Vercel the app
opens one connection per request (`NullPool`) and disables prepared statements for the connection pooler.

## Tests

```bash
cd backend
.venv/bin/python -m pytest          # 34 tests
```

Tests use **`TEST_DATABASE_URL`** (a separate PostgreSQL database). The suite refuses to run if it
points to the same database as `DATABASE_URL` or if its name does not contain `test`.
Tables are created at the start and truncated after every test.

| Required test | Where |
|---|---|
| Successful registration | `test_auth.py::test_register_success_stores_only_hash` |
| Successful login | `test_auth.py::test_login_success_returns_token` |
| Protected request rejected without valid authentication | `test_auth.py::test_protected_request_without_token_rejected`, `…_with_invalid_token_rejected`, `test_expired_token_rejected` |
| Successful creation of the main resource | `test_clubs.py::test_create_club_success` |
| Another user's unauthorized modification rejected | `test_clubs.py::test_other_user_cannot_update_or_delete_club`, `test_memberships.py::test_another_clubs_leader_cannot_decide` |
| Invalid input or a topic rule violation rejected | `test_clubs.py::test_create_club_invalid_input_rejected`, `test_memberships.py::test_duplicate_active_application_rejected`, `test_leader_cannot_apply_to_own_club`, `test_decision_only_on_pending` |

Other tests cover the database-level duplicate protection, re-applying, leaving, removing members,
filters, pagination, e-mail visibility and cascade deletion.

### Manual test checklist

- [ ] Register a new user, log out, log in again.
- [ ] Create a club, edit it, toggle recruiting, delete it (browser CRUD).
- [ ] Reload the page and **restart the backend**: the data is still there (PostgreSQL).
- [ ] As a student: apply → see *Pending* on *My clubs* → withdraw → apply again.
- [ ] As the leader: approve one application and reject another; the counts update.
- [ ] Rejected paths: apply twice (409), apply to own club (400), open another leader's applications (403), invalid form input (422 with field messages).
- [ ] Stop the backend and use the UI: a friendly "Cannot reach the server" message is shown.
- [ ] Check on a phone-sized screen and in dark mode.

## API overview

| Method | Path | Who | Description |
|---|---|---|---|
| POST | `/api/auth/register` | public | Create an account (201) |
| POST | `/api/auth/login` | public | Get a JWT access token |
| GET | `/api/me` | user | Current user |
| GET | `/api/me/memberships` | user | My applications and memberships |
| GET | `/api/me/clubs` | user | Clubs I lead, with pending counts |
| GET | `/api/clubs` | public | Directory: `search`, `category`, `recruiting`, `page`, `size` |
| GET | `/api/clubs/categories` | public | Category list |
| POST | `/api/clubs` | user | Create a club; the creator becomes the leader |
| GET | `/api/clubs/{id}` | public | Club details + `viewer` (my status, can I manage) |
| PATCH | `/api/clubs/{id}` | leader/admin | Update a club |
| DELETE | `/api/clubs/{id}` | leader/admin | Delete a club (204) |
| POST | `/api/clubs/{id}/applications` | user | Apply (201) |
| GET | `/api/clubs/{id}/applications?status=` | leader/admin | Applications to the club |
| POST | `/api/applications/{id}/approve` | leader/admin | Pending → approved |
| POST | `/api/applications/{id}/reject` | leader/admin | Pending → rejected |
| POST | `/api/applications/{id}/cancel` | applicant | Pending → cancelled |
| GET | `/api/clubs/{id}/members` | user | Members (e-mails only for leader/admin) |
| POST | `/api/clubs/{id}/leave` | member | Approved → left |
| DELETE | `/api/clubs/{id}/members/{user_id}` | leader/admin | Approved → removed |
| GET | `/api/health` | public | API + database health check |

Errors always look like `{"detail": "message"}`; validation errors (422) also carry
`"errors": [{"field": "name", "message": "..."}]`, which the frontend shows next to the field.
Status codes: 400 rule violation · 401 not authenticated · 403 not allowed · 404 not found · 409 conflict · 422 invalid input.

## Security notes

- Passwords are hashed with **Argon2id** (`argon2-cffi`); only the hash is stored. Login runs a hash check even for unknown e-mails and returns the same message, so attackers cannot tell which e-mails are registered.
- JWTs contain only the user id and expiry. Roles and ownership are always read from the database.
- Every protected endpoint uses the `CurrentUser` dependency; permission checks live in `services/permissions.py`.
- The frontend never uses `innerHTML` for data: all user text goes through `textContent`. A strict **Content-Security-Policy** (`script-src 'self'`, no inline scripts) is sent for all pages.
- Internal errors are logged on the server; the client only sees a generic message.
- Real secrets live in `backend/.env`, which git ignores. Only `.env.example` with placeholders is committed.
- The `?next=` redirect after login only accepts local page paths (no open redirect).

## Team and contributions

How the team splits the work (branches, merge requests, reviews, one brief per student): [docs/team/README.md](docs/team/README.md).

| Member | Primary responsibility | Main contributions |
|---|---|---|
| Student 1 | Database models, relationships, migrations, ERD, database tests | *fill in* |
| Student 2 | Backend CRUD, business rules, ownership checks, API tests | *fill in* |
| Student 3 | Frontend pages, forms, responsive styling, accessibility | *fill in* |
| Student 4 | Frontend API/auth integration, UI states, integration checks, README | *fill in* |

Workflow: `main` is protected; each feature is developed on a `feature/<name>` branch and merged
through a merge request reviewed by another member.

## AI-use statement

*To be completed by the team:* describe which AI tools were used, for which parts (for example scaffolding, test ideas, styling, debugging), and how every member reviewed, tested and can explain the submitted code. No secrets or personal data were shared with AI services.
