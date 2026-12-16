# Student 2: бэкенд (FastAPI)

**Роль из задания:** Backend CRUD, business rules, ownership checks and API tests.
**Твои MR:** `feature/auth-api` (шаг 3, ревью: Student 1) и `feature/clubs-api` (шаг 4, ревью: Student 4).
**Ты ревьюишь:** `feature/database` (Student 1) и `feature/frontend-pages` (Student 3).

Общие правила, порядок и шаблон MR — в [README.md](README.md). Начинай, когда смерджен
`feature/database`: модели, `get_db`, настройки и тестовые фикстуры уже есть (см. файл Student 1).

## Твои файлы

```
backend/app/main.py                 приложение, обработчики ошибок, заголовки безопасности
backend/app/deps.py                 DbSession, CurrentUser, OptionalUser
backend/app/core/security.py        Argon2, JWT
backend/app/core/errors.py          AppError и наследники
backend/app/schemas/                common, user, auth, club, membership
backend/app/services/               auth_service, permissions, club_service, membership_service
backend/app/routers/                auth, me, clubs, applications
backend/tests/test_auth.py, test_clubs.py, test_memberships.py
```

Архитектура: **router** (только HTTP: путь, статус, зависимости) → **service** (все правила) →
**models**. Роутер никогда не решает, можно ли действие. Роль пользователя всегда берётся из базы,
никогда из токена или тела запроса («Never trust a user ID or role supplied by the frontend»).

---

## MR 1 · `feature/auth-api`

### Ошибки — `core/errors.py`
`AppError(Exception)` с `status_code` и `detail`; наследники: `BadRequestError` 400 (правило запрещает
действие), `NotAuthenticatedError` 401, `ForbiddenError` 403, `NotFoundError` 404, `ConflictError` 409.

### `main.py`
- `FastAPI(title="ClubHub API", version="1.0.0")`; CORS только если задан `cors_origins`.
- Middleware заголовков: `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `X-Frame-Options: DENY`,
  и кроме `/docs`, `/redoc`, `/openapi.json` — CSP
  `default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`.
- Обработчики: `AppError` → `{"detail": ...}` (+ `WWW-Authenticate: Bearer` для 401);
  `RequestValidationError` → **422 `{"detail": "Please check the highlighted fields.", "errors": [{"field": "name", "message": "..."}]}`**
  (без `body`/`query`/`path` в пути поля, без префикса `Value error, `) — фронтенд показывает это под полями;
  любое другое исключение → 500 `{"detail": "Something went wrong on the server. Please try again."}`, traceback только в лог.
- `GET /api/health` → `SELECT 1` → `{"status": "ok", "database": "ok"}`.
- Роутеры подключаются, а **в самом конце** `StaticFiles(directory=FRONTEND_DIR, html=True)` на `/`, если папка есть
  и не `on_vercel` (так `/api` важнее статики, а фронт и API на одном origin — без CORS).

### Безопасность — `core/security.py`
- `PasswordHasher()` из argon2-cffi. `hash_password`, `verify_password(password, hash | None)`.
  Для неизвестного e-mail всё равно проверять против заранее посчитанного `_DUMMY_HASH` — одинаковое
  время ответа, нельзя узнать, какие e-mail зарегистрированы.
- `create_access_token(user_id) -> (token, seconds)`: payload `{"sub": str(id), "iat", "exp", "type": "access"}`, HS256.
- `decode_access_token(token) -> int | None`: требовать `sub`, `exp`, `iat`; `type == "access"`; любая ошибка → None.

### Зависимости — `deps.py`
`HTTPBearer(auto_error=False)`. `get_current_user`: нет заголовка → 401 «Authentication required.»;
токен невалидный или пользователя нет → 401 «Invalid or expired token. Please log in again.».
`get_optional_user`: нет заголовка → `None`, но *плохой* токен → 401 (чтобы фронт заметил истёкшую сессию).
Алиасы `DbSession`, `CurrentUser`, `OptionalUser` через `Annotated`.

### Схемы — `schemas/`
- `common.py`: `InputModel` (`str_strip_whitespace=True`, `extra="forbid"`), `ORMModel` (`from_attributes=True`),
  `Page[T]` (`items, total, page, size, pages`), `Message(detail)`.
- `user.py`: `UserPublic(id, full_name)` → `UserContact(+email)` → `UserRead(+role, created_at)`.
- `auth.py`: `RegisterRequest(email: EmailStr → lower(), full_name 2–100, без < >, пробелы схлопнуть,
  password 8–128 с минимум одной буквой и одной цифрой)`; `LoginRequest(email: str 3–255 → lower(), password 1–128)`
  — при входе обычная строка, а не EmailStr (только сравнение с базой); `TokenResponse(access_token, token_type="bearer", expires_in, user: UserRead)`.

### Сервис и роуты
- `services/auth_service.py`: `register_user` (занятый e-mail → 409 «An account with this e-mail already exists.»,
  и то же при `IntegrityError` гонки), `authenticate` (неверно → 401 «Incorrect e-mail or password.», один текст на оба случая).
- `routers/auth.py`: `POST /api/auth/register` → 201 `UserRead`; `POST /api/auth/login` → 200 `TokenResponse`.
- `routers/me.py`: `GET /api/me` → `UserRead`. (`/me/memberships` и `/me/clubs` — во втором MR.)

### Тесты — `tests/test_auth.py` (8)
регистрация хранит только хэш (в базе нет пароля, хэш начинается с `$argon2`); повторный e-mail 409;
слабый пароль 422 с полем `password`; вход возвращает токен; неверный пароль 401; запрос без токена 401;
с мусорным токеном 401; с истёкшим токеном 401 (подписать токен с `exp` в прошлом).

### План коммитов
1. `Add error types and JSON error handlers`
2. `Add Argon2 password hashing and JWT tokens`
3. `Add registration and login endpoints`
4. `Add current user dependency and /api/me`
5. `Add authentication tests`

---

## MR 2 · `feature/clubs-api`

### Права — `services/permissions.py`
`can_manage_club(user, club)` = `user.id == club.leader_id or user.is_admin`;
`ensure_can_manage_club` → иначе 403 «Only the leader of this club can do this.».

### Схемы — `schemas/club.py`, `schemas/membership.py`
- `ClubCreate`: `name` 3–80, `description` 10–2000, `category: ClubCategory`, `founded_year: int | None` (≥ 1990
  и не больше текущего года → «cannot be in the future»), `is_recruiting = True`.
- `ClubUpdate` (PATCH): все поля необязательны; пустое тело → 422 «Provide at least one field to update»;
  `null` запрещён для всех полей, кроме `founded_year`.
- `ClubRead`: `id, name, description, category, founded_year, is_recruiting, leader: UserPublic, member_count, created_at, updated_at`;
  **`member_count` = одобренные + 1 (лидер)**. Удобно: `ClubRead.build(club, approved_count, **extra)`.
- `ClubDetail(ClubRead)` + `viewer: {authenticated, is_leader, can_manage, membership: {id, status} | None}` —
  по нему фронт решает, какие кнопки показать. `LeaderClubRead(ClubRead)` + `pending_count`.
  `CategoryOption(value, label)`, `ClubBrief(id, name, category)`.
- `ApplicationCreate(message ≤ 500 | None)`; `MembershipRead(id, club_id, status, message, created_at, updated_at, decided_at)`;
  `ApplicationRead(+applicant: UserContact)`; `MyMembershipRead(+club: ClubBrief)`;
  `MemberRead(user_id, full_name, email | None, role: "leader" | "member", joined_at, membership_id | None)`.

### Клубы — `services/club_service.py` + `routers/clubs.py`
`CATEGORY_LABELS`: Creative, Music & Performance, Special interest, Research, Leadership,
**Policy makers & Debate**, Charity, Sports, Other.

| Метод и путь | Кто | Ответ |
|---|---|---|
| `GET /api/clubs/categories` | все | `[{value, label}]` |
| `GET /api/clubs?search=&category=&recruiting=&page=1&size=12` | все | `Page[ClubRead]`, сортировка по имени, `size` ≤ 50, `search` ≤ 100 ищет в имени и описании через `ILIKE` с экранированием `% _ \` |
| `POST /api/clubs` | вошедший | 201 `ClubRead`, создатель становится лидером; занятое имя (без учёта регистра) → 409 «A club with this name already exists.» |
| `GET /api/clubs/{id}` | все (`OptionalUser`) | `ClubDetail` |
| `PATCH /api/clubs/{id}` | лидер/админ | `ClubRead`; иначе 403 |
| `DELETE /api/clubs/{id}` | лидер/админ | 204, заявки удаляются каскадом |
| `GET /api/me/clubs` | вошедший | `list[LeaderClubRead]` клубов, где он лидер |

Счётчики — коррелированными подзапросами (`count` по memberships со статусом), без N+1.
Проверку имени делать и заранее, и ловить `IntegrityError` при commit (гонка двух запросов).

### Заявки и участники — `services/membership_service.py`
Машина состояний (обязательно docstring в начале файла):
`(нет) → PENDING`; лидер: `PENDING → APPROVED | REJECTED`, `APPROVED → REMOVED`; студент: `PENDING → CANCELLED`, `APPROVED → LEFT`.

| Метод и путь | Правила | Ответ |
|---|---|---|
| `POST /api/clubs/{id}/applications` `{message}` | лидер своего клуба → 400; клуб не набирает → 400; уже pending → 409 «You already have a pending application to this club.»; уже участник → 409 «You are already a member of this club.»; `IntegrityError` от индекса → 409 | 201 `MembershipRead` |
| `GET /api/clubs/{id}/applications?status=` | лидер/админ, иначе 403 | `list[ApplicationRead]`, новые сверху |
| `POST /api/applications/{id}/approve` и `/reject` | строку взять **`SELECT … FOR UPDATE`**; не лидер → 403; статус не pending → 409 «This application is already approved.»; записать `decided_by_id`, `decided_at` | `MembershipRead` |
| `POST /api/applications/{id}/cancel` | только своя → 403; только pending → 409 | `MembershipRead` |
| `POST /api/clubs/{id}/leave` | лидер не может → 400 «The leader cannot leave the club. Delete the club instead.»; не участник → 409 | `MembershipRead` (status left) |
| `GET /api/clubs/{id}/members` | вошедший; лидер первым, потом одобренные по дате; **e-mail только лидеру/админу**, остальным `null` | `list[MemberRead]` |
| `DELETE /api/clubs/{id}/members/{user_id}` | лидер/админ; не участник → 404 | `MembershipRead` (status removed) |
| `GET /api/me/memberships` | вошедший | `list[MyMembershipRead]`, вся история, свежие сверху |

Неизвестный клуб/заявка → 404 «Club not found.» / «Application not found.».

### Тесты — `tests/test_clubs.py` (11) и `tests/test_memberships.py` (16)
Клубы: создание 201; неверный ввод 422 с полями; имя уникально без учёта регистра 409; чужой не может
PATCH/DELETE (403); лидер правит и удаляет; PATCH с `{}` и с `null` → 422; админ управляет любым клубом
(сделать роль admin прямо в базе через `db`); поиск/категория/recruiting в каталоге; `viewer` в карточке клуба;
`/me/clubs` считает pending; `founded_year` сохраняется, будущий год → 422 с полем `founded_year`.
Заявки: подача 201; повторная 409; база сама блокирует вторую активную строку; лидер не может подать в свой;
клуб не набирает → 400; одобрение и участник в списке; лидер другого клуба → 403; решение только по pending → 409;
отклонённый может подать снова; отмена только своей pending; выйти и вступить снова; лидер не может выйти;
лидер удаляет участника, другие не могут; фильтр заявок по статусу; история в `/me/memberships`;
удаление клуба удаляет его заявки.

### План коммитов
1. `Add club schemas and ownership check`
2. `Add club CRUD and directory with search and filters`
3. `Add applications with one active membership rule`
4. `Add approve, reject and cancel with row locking`
5. `Add member list, leaving and removing members`
6. `Add club and membership tests`

### Готово, когда
`make test` (всего с тестами Student 1 ≥ 35) и `make lint` зелёные; в `/docs` видны все эндпоинты;
руками в Swagger: с токеном студента `POST /api/applications/{id}/approve` чужого клуба → 403.

---

## На защите тебя спросят
- Где проверяется, что одобрять может только лидер? Почему роль не берём из токена?
- Что будет, если два лидера одновременно нажмут Approve? (`FOR UPDATE`, второй получит 409)
- Почему 409, а не 400, при повторной заявке? Чем 401 отличается от 403?
- Как хранится пароль и почему вход с неизвестным e-mail длится столько же, сколько с неверным паролем?
- Пройди путь Approve: роут → `get_current_user` → `decide` → commit → ответ.
