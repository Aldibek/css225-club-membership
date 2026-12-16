# Командная работа: кто что делает и в каком порядке

Задание требует: **«Shared GitLab repository, meaningful commits, branches and merge requests»** и
**«Every member must contribute code, review another member’s work and understand the complete
request–response flow»**. На защите у каждого отдельная оценка (8 баллов), и спрашивают про *свою* часть.

Поэтому проект собирается заново в общем GitLab-репозитории: каждый студент пишет свою часть
в своей ветке, открывает merge request (MR), другой студент делает ревью и мерджит.
Итог должен работать **так же, как эталон**: https://css225-club-membership.vercel.app
(те же таблицы, эндпоинты, коды ошибок, страницы и дизайн).

| Студент | Роль (из задания) | Файл с заданием |
|---|---|---|
| Student 1 | Database models, relationships, migrations, ERD, database tests | [student-1-database.md](student-1-database.md) |
| Student 2 | Backend CRUD, business rules, ownership checks, API tests | [student-2-backend.md](student-2-backend.md) |
| Student 3 | Frontend pages, forms, responsive styling, accessibility | [student-3-frontend.md](student-3-frontend.md) |
| Student 4 | API/auth integration, UI states, integration checks, README, deploy | [student-4-integration.md](student-4-integration.md) |

## Главные правила

1. **Код пишете вы.** Помощь ИИ-инструмента разрешена заданием, но её нужно указать в README
   (раздел AI-use), и вы должны уметь объяснить каждую строку своей части. Не копируйте файлы из
   эталонного репозитория: делайте по спецификации в своём файле, а эталон используйте только чтобы
   сверить *поведение* (открыть сайт, посмотреть /docs).
2. **Никаких прямых пушей в `main`.** Только ветка → MR → ревью другого студента → merge.
   В GitLab: Settings → Repository → Protected branches → `main`: *Allowed to push: No one*,
   *Allowed to merge: Developers + Maintainers*.
3. **Осмысленные коммиты**: маленькие, по одной мысли, в повелительном наклонении на английском:
   `Add memberships table with partial unique index`, а не `fix`, `update`, `done`.
   В каждом MR 3–8 коммитов.
4. **Секреты не коммитим.** `backend/.env` в `.gitignore`; в репозитории только `backend/.env.example`.
5. Перед MR у себя обязательно: `make lint` и `make test` зелёные (для фронтенда — ручная проверка
   по чек-листу из своего файла).

## Порядок (что после чего мерджится)

```
Шаг 1  S4  chore/project-setup            каркас проекта                    ревью: S1
Шаг 2  S1  feature/database               модели, миграция, тестовая база   ревью: S2   ┐ параллельно
       S3  feature/frontend-ui            HTML, CSS, ui.js                   ревью: S4   ┘
Шаг 3  S2  feature/auth-api               регистрация, вход, JWT, /api/me    ревью: S1   ┐ параллельно
       S4  feature/frontend-integration   api.js, auth.js, шапка, login/reg  ревью: S3   ┘
Шаг 4  S2  feature/clubs-api              клубы, заявки, участники + тесты   ревью: S4
Шаг 5  S3  feature/frontend-pages         каталог, клуб, мои клубы, панель   ревью: S2   ┐ параллельно
       S1  feature/sdu-data               seed клубов SDU, тесты БД, ERD     ревью: S3   ┘
Шаг 6  S4  docs/readme-and-deploy         README, деплой, итоговая проверка  ревью: все
```

Пока чужая часть не смерджена, можно начинать: контракт (имена функций, эндпоинты, JSON) записан
в файлах заданий, так что все пишут под одни и те же договорённости.

## Как работать с веткой (одинаково для всех)

```bash
git clone <ссылка на GitLab>            # один раз
cd css225-club-membership
git switch main && git pull             # всегда начинайте со свежего main
git switch -c feature/database          # ваша ветка из таблицы выше
# ... пишете код, проверяете ...
git add -p                              # добавляйте по кусочку, проверяя что коммитите
git commit -m "Add users table and Alembic setup"
git push -u origin feature/database     # первый пуш ветки
```

Затем в GitLab: **Merge requests → New merge request** → source = ваша ветка, target = `main`,
**Reviewer** = студент из таблицы, описание по шаблону ниже. После замечаний правите в той же ветке
и снова `git push`. Мерджит ревьюер, когда всё ок (кнопка **Merge**, галочка *Delete source branch*).

Если `main` ушёл вперёд: `git switch main && git pull && git switch <ваша-ветка> && git merge main`,
решить конфликты, `git push`.

## Шаблон описания MR

```markdown
## What
Короткое описание, что добавлено.

## Why
Какой пункт задания / темы 9 это закрывает.

## How to check
1. make migrate && make test
2. Открыть http://127.0.0.1:8000/... и сделать ...

## Checklist
- [ ] make lint и make test проходят
- [ ] нет секретов и .env в коммитах
- [ ] я могу объяснить каждую строку этого MR
```

## Как делать ревью (обязательно для каждого)

Ревьюер не просто жмёт Merge: скачивает ветку (`git fetch && git switch <ветка>`), запускает
`make test`, проверяет руками и оставляет **минимум 1–2 содержательных комментария** в diff
(вопрос, замечание или «почему так?»). Автор отвечает или исправляет. Это и есть
«review another member’s work» из задания — экзаменатор увидит обсуждение в MR.

## Как дать задание своему инструменту

Если вы используете помощника для кода, дайте ему примерно такой запрос (подставьте номер и шаг):

> Ты помогаешь студенту Student N в командном проекте. Прочитай `docs/team/README.md` и
> `docs/team/student-N-....md`. Сделай только шаг «<название ветки>»: создай ветку, напиши код по
> спецификации из файла, делай маленькие осмысленные коммиты как в плане коммитов, запусти проверки
> из раздела «Готово, когда», затем `git push -u origin <ветка>`. Не трогай файлы чужих частей.
> Не копируй код из других репозиториев. После каждого коммита коротко объясни мне, что изменилось
> и почему, чтобы я мог это объяснить на защите.

После этого **прочитайте diff сами** и попросите объяснить всё, что непонятно.

## Итог (что должно получиться)

- В GitLab ≥ 9 смердженных MR, у каждого студента минимум 2 своих MR и минимум 2 ревью чужих.
- `git log --format='%an' | sort | uniq -c` показывает коммиты всех четверых.
- Работает всё из чек-листа задания; 35+ тестов проходят на отдельной тестовой базе.
- В README таблица вкладов со ссылками на MR каждого и честный AI-use statement.
