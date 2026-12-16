# Student 4: интеграция, авторизация на фронте, README и деплой

**Роль из задания:** Frontend API/authentication integration, UI states, integration checks and README coordination.
**Твои MR:** `chore/project-setup` (шаг 1, ревью: Student 1), `feature/frontend-integration` (шаг 3, ревью: Student 3),
`docs/readme-and-deploy` (шаг 6, ревью: все трое).
**Ты ревьюишь:** `feature/frontend-ui` (Student 3) и `feature/clubs-api` (Student 2).
**Ты координатор репозитория:** создаёшь GitLab-проект, приглашаешь остальных, защищаешь `main`.

Общие правила и порядок — в [README.md](README.md).

## Твои файлы

```
.gitignore, .vercelignore, Makefile, requirements.txt, server.py, vercel.json
backend/requirements.txt, backend/requirements-dev.txt, backend/pyproject.toml, backend/.env.example
public/js/api.js                    единая обёртка над fetch
public/js/auth.js                   хранение сессии (JWT)
public/js/layout.js                 шапка, меню, выход, футер
public/js/pages/login.js, register.js
README.md, docs/DEFENCE.md
```

---

## MR 1 · `chore/project-setup` (самый первый)

0. GitLab: **New project** `css225-club-membership` (Private, но доступ экзаменаторам), Members → пригласить
   троих как **Developer**, Protected branches → `main`: push — *No one*, merge — *Developers + Maintainers*.
   Первый коммит README делаешь через ветку и MR, как все.
1. Структура папок: `backend/app/{core,db,models,schemas,services,routers}` (с `__init__.py`), `backend/tests`,
   `backend/scripts`, `public/{css,js/pages}`, `docs/team` (скопируй сюда эти 5 файлов с заданиями).
2. `requirements.txt` в корне — точные версии рантайма (Vercel читает именно его, **без `-r` внутри**):
   `fastapi==0.168.1`, `uvicorn[standard]==0.57.0`, `SQLAlchemy==2.1.10`, `psycopg[binary]==3.3.10`, `alembic==1.20.1`,
   `pydantic==2.14.4`, `pydantic-settings==2.16.4`, `email-validator==2.4.0`, `argon2-cffi==25.1.0`, `PyJWT==2.15.1`.
   `backend/requirements.txt` = `-r ../requirements.txt`; `backend/requirements-dev.txt` = `-r requirements.txt` +
   `pytest==9.2.0`, `httpx==0.29.0`, `httpx2==2.18.1`, `ruff==0.17.7`.
3. `backend/pyproject.toml`: ruff (`line-length = 100`, `target-version = "py312"`, правила `E, F, I, B, UP, SIM`, ignore `B008`),
   pytest (`testpaths = ["tests"]`).
4. `backend/.env.example` — только заглушки: `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/club_membership`,
   `TEST_DATABASE_URL=…/club_membership_test`, `JWT_SECRET=change-me-to-a-long-random-string` (+ как сгенерировать),
   `JWT_ALGORITHM=HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=120`, `CORS_ORIGINS=[]`.
5. `.gitignore`: `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.env`, `*.env`, `!.env.example`, `.env.*`, `.vercel`, `.DS_Store`.
6. `Makefile` (запуск из корня): `install` (venv + dev-зависимости), `db` (`createdb club_membership` и `club_membership_test`),
   `migrate` (`alembic upgrade head`), `seed` (`python -m scripts.seed --reset`), `run` (`uvicorn app.main:app --reload`),
   `test` (`pytest`), `lint` (`ruff check` + `ruff format --check`), `format`.
7. `README.md`: заглушка с названием, темой 9, составом команды и ссылкой на `docs/team/README.md`.

Коммиты: `Add project structure and pinned dependencies`, `Add Makefile and environment template`,
`Add team workflow and task briefs`.

---

## MR 2 · `feature/frontend-integration`

### `auth.js` — сессия
Ключи `localStorage`: `clubhub.token`, `clubhub.user`, `clubhub.expires` (мс). Функции: `saveSession({access_token, expires_in, user})`,
`clearSession()`, `getToken()` (просроченный токен сразу удаляет и возвращает `null`), `getUser()`, `updateCachedUser(user)`,
`isLoggedIn()`, `loginUrl(next = текущая страница)` → `/login.html?next=…`, **`safeNext(value)`** — пускает только
наши пути вида `/my.html?tab=…` (защита от open redirect через `?next=https://evil`).
В браузере хранится только токен и копия профиля — все данные клубов всегда из API.

### `api.js` — все запросы проекта идут только через него
```js
api(path, { method = "GET", body, auth = true, signal })   // path без /api: api("/clubs?page=1")
```
- Добавляет `Accept: application/json`, при наличии токена `Authorization: Bearer <token>`,
  при `body` — `Content-Type: application/json` и `JSON.stringify`.
- Сеть недоступна → `ApiError(0, "Cannot reach the server. Check your connection and try again.")`; `AbortError` пробрасывать как есть.
- `204` → `null`. JSON читать только если `content-type` JSON.
- **Проверка статуса**: не `ok` → `ApiError(status, data.detail || запасной текст, data.errors || [])`.
  Запасные тексты: 400 «This action is not allowed.», 401 «Please log in to continue.», 403 «You do not have permission to do this.»,
  404 «We could not find what you were looking for.», 409 «This conflicts with the current state. Refresh and try again.»,
  422 «Please check the highlighted fields.», 500 «Something went wrong on the server. Please try again.».
- **401 при отправленном токене** → `clearSession()`, `flash("Your session has expired. Please log in again.", "info")`, переход на `loginUrl()`.
- `class ApiError extends Error { status; fieldErrors }` (`fieldErrors` = `[{field, message}]` из 422 бэкенда).
- `getCategories()` — один запрос `/clubs/categories` на страницу (кэш в промисе).

### `layout.js` — `initLayout({ active, requireAuth = false })`
- Если `requireAuth` и не вошёл → переход на `loginUrl()`.
- Шапка: логотип ClubHub, навигация `Explore clubs` (`/`), `My clubs` и `Leader dashboard` (только вошедшим),
  активный пункт `aria-current="page"`; справа гостю «Log in» / «Sign up», вошедшему аватар с именем и «Log out»;
  кнопка темы (`aria-pressed`, сохраняет в `clubhub.theme`); на мобильном — кнопка меню (`aria-expanded`).
- `logout()` → `clearSession()`, `flash("You have been logged out.")`, на `/`. Футер, `showFlash()`.

### `login.js`, `register.js`
- Вход: `POST /auth/login` (`auth: false`) → `saveSession` → `flash("Welcome back, <имя>!")` → `safeNext(?next)` или `/`.
  401 → текст в `.form-error`. Уже вошёл → сразу на `/`.
- Регистрация: проверка в браузере (имя ≥ 2, e-mail, пароль ≥ 8 с буквой и цифрой, повтор пароля совпадает) +
  `POST /auth/register` → сразу вход → на `next`. 422 → ошибки под полями (`showFormError` из `ui.js`),
  409 → «An account with this e-mail already exists.» под полем e-mail.
- Кнопка заблокирована на время запроса (`withBusy`). Ссылка «Create an account» передаёт тот же `?next=`.

Коммиты: `Add session storage for the access token`, `Add API client with status and error handling`,
`Add shared header with auth-aware navigation`, `Add login and registration pages`.

Готово, когда: регистрация → вход → в шапке имя → Log out; истёкший токен (поменяй `clubhub.expires` в DevTools)
→ переход на вход с сообщением; неверный пароль → ошибка над формой; в Network видно `Authorization: Bearer …`.

---

## MR 3 · `docs/readme-and-deploy` (последний)

### Деплой (Vercel + Neon), необязательно, но даёт ссылку для экзаменаторов
- `server.py` в корне: добавляет `backend` в `sys.path` и `from app.main import app` (Vercel находит FastAPI сам).
- `vercel.json`: `functions."server.py".excludeFiles` = `{public/**,docs/**,backend/tests/**,backend/scripts/**,backend/alembic/**,**/__pycache__/**}`;
  `headers` для `/((?!docs|redoc|openapi\.json).*)` — те же CSP, nosniff, Referrer-Policy, X-Frame-Options, что в `main.py`.
  Папка `public/` отдаётся CDN Vercel.
- `.vercelignore`: `.env`, `**/.env`, `.env.*`, `backend/.venv`, кэши.
- База: Vercel → Storage → **Neon** (Marketplace) → подключить к проекту. Переменные: `DATABASE_URL` даёт Neon,
  `JWT_SECRET` добавить вручную (длинный случайный, **никому не пересылать**).
- Миграции и демо-данные на Neon — со своего компьютера через **unpooled** URL, файл с переменными потом удалить:
  `vercel env pull /tmp/neon.env` → `alembic -x db_url=<DATABASE_URL_UNPOOLED> upgrade head` →
  `DATABASE_URL=<…> python -m scripts.seed --reset` → `rm /tmp/neon.env`.
- Проверка: `/api/health` → `{"status":"ok","database":"ok"}`, `/docs` открывается, `/api/me` без токена → 401.

### README.md (по требованиям задания)
Разделы: описание и тема 9; ссылка на сайт; **Features**; **Business rules** (что проверяет бэкенд); **Architecture**
(схема Browser → FastAPI → SQLAlchemy → PostgreSQL и дерево папок); **Getting started** (шаги с нуля: PostgreSQL,
`make install`, `.env`, `make db migrate seed run`) — проверь на чистой машине товарища, что по README всё поднимается;
**Demo data** (клубы SDU, люди вымышленные, пароль `Demo12345`, таблица демо-аккаунтов); **Deployment**;
**Tests** (`make test`, отдельная база, что покрыто) + ручной чек-лист; **API overview** (таблица эндпоинтов);
**Security notes**; **Team and contributions** — таблица: студент, роль, *ссылки на его MR*, что ревьюил;
**AI-use statement** — честно: какие инструменты, для чего, как проверяли.

`docs/DEFENCE.md`: план 15 минут (0–2 проблема и архитектура, 2–7 демо, 7–13 по 1,5 минуты каждому, 13–15 вопросы),
сценарий демо и путь одного действия (Approve) от кнопки до базы.

### Итоговая проверка интеграции (по чек-листу задания)
Регистрация и вход; защищённые запросы без токена → 401; фронт показывает данные PostgreSQL через FastAPI;
CRUD клуба переживает перезагрузку и перезапуск бэкенда; чужой клуб нельзя изменить (403); бизнес-правило
отклоняет неверные действия (409/400); видны состояния загрузки, пусто, ошибка; тесты на отдельной базе; секретов в git нет
(`git log -p | grep -i secret`); товарищ поднимает проект по README.

Коммиты: `Add Vercel entrypoint and deployment config`, `Write README with setup, tests and API overview`,
`Add defence plan`, `Add contribution table and AI-use statement`.

---

## На защите тебя спросят
- Где хранится токен и что происходит, когда он истекает? Почему роль не хранится в токене?
- Покажи `api.js`: как проверяется статус ответа, как 422 попадает под нужное поле?
- Как фронт и бэк общаются локально без CORS? Что меняется на Vercel?
- Что такое `safeNext` и от чего защищает?
- Как другой человек запускает проект по README? Где секреты и почему их нет в git?
