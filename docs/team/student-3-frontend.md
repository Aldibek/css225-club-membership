# Student 3: фронтенд (страницы, стили, доступность)

**Роль из задания:** Frontend pages, forms, responsive styling and accessibility.
**Твои MR:** `feature/frontend-ui` (шаг 2, ревью: Student 4) и `feature/frontend-pages` (шаг 5, ревью: Student 2).
**Ты ревьюишь:** `feature/frontend-integration` (Student 4) и `feature/sdu-data` (Student 1).
**Ты ведёшь живое демо на защите.**

Общие правила и порядок — в [README.md](README.md). Стек по заданию: только HTML, CSS и чистый JS
(ES-модули, `fetch` + `async/await`), **без фреймворков и сборщиков**. Все данные — только из API
(PostgreSQL), никаких захардкоженных списков клубов в JS.

## Твои файлы

```
public/index.html, club.html, my.html, dashboard.html, login.html, register.html
public/favicon.svg
public/css/styles.css
public/js/theme.js                  тема до отрисовки (без мигания)
public/js/ui.js                     h(), иконки, тосты, состояния, формы, диалоги
public/js/pages/clubs.js            каталог (главная)
public/js/pages/club.js             страница клуба
public/js/pages/my.js               «My clubs»
public/js/pages/dashboard.js        панель лидера
```

Чужие модули, которые ты импортируешь (их делает Student 4, контракт ниже):
`api.js` → `api(path, {method, body, auth, signal})`, `ApiError {status, message, fieldErrors}`, `getCategories()`;
`auth.js` → `getUser()`, `isLoggedIn()`, `loginUrl()`; `layout.js` → `initLayout({active, requireAuth})`.

---

## MR 1 · `feature/frontend-ui`

### Дизайн «campus bulletin board»
Кремовая «бумага», чёрные контуры, жёсткие тени без размытия, яркие цвета категорий, скруглённый шрифт заголовков.
Сверяй с https://css225-club-membership.vercel.app — должно выглядеть так же.

CSS-переменные в `:root` (и тёмная тема через `[data-theme="dark"]`):

| Переменная | Светлая | Тёмная |
|---|---|---|
| `--bg` / `--surface` / `--surface-2` | `#fbf6ec` / `#fffdf8` / `#f3ecdd` | `#121019` / `#1c1926` / `#272233` |
| `--ink`, `--text` | `#17151f` | `#f4efe4` |
| `--text-muted` | `#5e5a6b` | `#aca6bb` |
| `--primary` / `--on-primary` | `#5b3df5` / `#fff` | `#9d87ff` / `#17151f` |
| `--yellow`, `--coral` | `#ffd23f`, `#ff6b4a` | те же |
| `--success`, `--danger`, `--warning` (+ `-soft`) | `#0f9d63`, `#d92d20`, `#8a5a00` | `#4ee3a0`, `#ff7a68`, `#ffd23f` |
| `--shadow-sm/--shadow/--shadow-lg` | `2px 2px 0`, `4px 4px 0`, `8px 8px 0` цвета `--ink` | тень чёрная |
| `--radius-sm/--radius/--radius-lg`, `--bw` | `10px`, `16px`, `24px`, рамка `2px` | |

Шрифты: `--font: ui-sans-serif, system-ui, …`; `--font-display: ui-rounded, "SF Pro Rounded", "Nunito", "Arial Rounded MT Bold", var(--font)`,
заголовки 800–900. Цвета категорий: `.cat--creative #ff8fc7`, `--music_performance #ffa36c`, `--special_interest #b69cff`,
`--research #4cc9f0`, `--leadership #ffd23f`, `--debate #ff7b7b`, `--charity #7ee0d1`, `--sports #3ddc97`, `--other #d9d4c7`.

Компоненты (классы): `.site-header` (липкая шапка с нижней рамкой), `.btn` + `--primary/--ghost/--light/--danger/--sm/--block`,
`.card`, `.badge` (статусы pending жёлтый, approved зелёный, rejected/removed красный, cancelled/left серый),
`.chips` (фильтр категорий), `.switch`, `.search`, `.grid` клубов (1 → 2 → 3 колонки), `.tabs/.tab`, `.field`,
`.field__error`, `.form-error`, `.toasts`, `dialog`, `.skeleton`, `.empty-state`, `.pagination`, `.hero` со «стикерами»
клубов (повёрнуты, `cat--*`), `.ticker` (бегущая строка названий клубов), `.skip-link`.
Mobile-first, `:focus-visible` с заметным кольцом (`--focus`), `prefers-reduced-motion` отключает анимации.

### HTML-страницы (6 штук, одинаковый каркас)
`<html lang="en">`, `meta viewport`, `<title>… · ClubHub</title>`, favicon, `styles.css`, **`<script src="/js/theme.js">`**
(обычный, в head — ставит `data-theme` до отрисовки) и `<script type="module" src="/js/pages/<page>.js">`.
В body: `a.skip-link` → `#main`, `<header id="site-header">`, `<main id="main">`, `<footer id="site-footer">`,
`<div id="toasts" class="toasts" role="status" aria-live="polite">`.
**Никаких inline-скриптов и `style="..."`** — сервер отдаёт строгий CSP (`script-src 'self'; style-src 'self'`).
`index.html`: hero «Find your people at SDU.», подзаголовок, `#hero-actions`, `#hero-stats`, стикеры
Qazaq DC / Speaking Club / Demeu / Vision Club, бегущая строка клубов SDU; секция «Club directory» с формой
`#filters` (`role="search"`: поиск + переключатель «Recruiting only»), `#category-chips`, `#club-grid` (`aria-live`), `#pagination`.
`login.html`/`register.html`: форма с `<label for>`, `aria-describedby` на `<p class="field__error" id="<поле>-error">`,
`.form-error role="alert"` над полями (их логику подключает Student 4).

### `theme.js`
Читает `localStorage["clubhub.theme"]`, иначе `prefers-color-scheme`; ставит `document.documentElement.dataset.theme`.

### `ui.js` — общие функции (контракт для всех страниц)
| Функция | Что делает |
|---|---|
| `h(tag, attrs, ...children)` | создаёт элемент; текст **только через `textContent`**, атрибут `text`, обработчики `onclick` и т.п., `null` дети пропускаются. Никогда `innerHTML` с данными пользователя → нет XSS |
| `icon(name)` | inline SVG-иконка (grid, users, crown, calendar, search, sun, moon, arrowRight, alert, inbox, check, x…) |
| `toast(msg, type)`, `flash(msg, type)` + `showFlash()` | уведомление сейчас / после перехода (через sessionStorage) |
| `renderLoading(el, {label, skeletons})`, `renderEmpty(el, {title, text, action, iconName})`, `renderError(el, error, onRetry)`, `doneLoading(el)` | состояния загрузки / пусто / ошибка (с кнопкой «Try again»), `aria-busy` |
| `setBusy(btn, busy, label)`, `withBusy(btn, label, fn)` | блокировать кнопку на время запроса |
| `clearFieldErrors(form)`, `showFormError(form, error)`, `setFieldError(form, field, msg)` | 422 → текст под полем по `error.fieldErrors`, остальное в `.form-error`, фокус на первом ошибочном поле |
| `confirmDialog({title, message, confirmText, danger}) → Promise<bool>` | `<dialog>` подтверждения |
| `formatDate`, `timeAgo`, `pluralize`, `capitalize`, `avatar(name)`, `statusBadge(status)`, `categoryBadge(value, label)`, `param(name)`, `debounce(fn, ms)` | помощники |

### План коммитов
1. `Add page skeletons with accessible landmarks`
2. `Add design tokens, light and dark themes`
3. `Add components and responsive layout`
4. `Add DOM helpers and UI state utilities`

### Готово, когда
Страницы открываются через `make run` без ошибок в консоли; переключение темы работает; на ширине 375px
ничего не вылезает; Tab по странице: виден фокус, первым идёт «Skip to content».

---

## MR 2 · `feature/frontend-pages` (после `feature/clubs-api` и `feature/frontend-integration`)

Каждая страница начинается с `initLayout({active: "...", requireAuth})` и показывает загрузку → данные / пусто / ошибку.
Для всех действий: кнопка блокируется (`withBusy`), успех → `toast`, ошибка → `toast(error.message, "error")`
или ошибки под полями для 422/409.

### `clubs.js` — каталог
- Состояние фильтров в URL (`?search=&category=&recruiting=1&page=`), чтобы ссылку можно было отправить.
- Поиск с `debounce` 300 мс; чипы категорий из `getCategories()` (+ «All»), переключатель «Recruiting only».
- `api('/clubs?…size=9')` с `AbortController` (старый запрос отменяется при новом вводе).
- Карточка: монограмма из 2 букв на цвете категории, название, `categoryBadge`, «Recruiting», 3 строки описания,
  лидер с аватаром, `member_count`. Ссылка на `/club.html?id=`.
- Пусто: «No clubs match your filters» + кнопка «Clear filters» (или «No clubs yet»). Пагинация «Page X of Y».
- Hero: кнопки зависят от входа (гость — «Create a free account»/«Browse clubs»), статистика Clubs/Categories.

### `club.js` — страница клуба (`?id=`)
- `api('/clubs/{id}')` → шапка цвета категории, бейджи, «Led by …», «N members», **«Founded YYYY»** (если есть), описание.
- Боковая карточка по `viewer`: гость → «Log in to apply»; лидер/админ → «Open leader dashboard»;
  `membership.status == pending` → «Application pending» + «Withdraw» (confirmDialog → `POST /applications/{id}/cancel`);
  `approved` → «You’re a member» + «Leave club» (confirm → `POST /clubs/{id}/leave`);
  иначе если набирает — форма с `<textarea>` (до 500 символов, счётчик) → `POST /clubs/{id}/applications`;
  не набирает — «Not recruiting right now».
- Участники (только вошедшим): `api('/clubs/{id}/members')`, лидер с бейджем «Leader», «Joined …»;
  **показывать первые 24 и кнопку «Show all N members»** (в больших клубах SDU по 100+ человек).
- 404 → «Club not found».

### `my.js` — «My clubs» (`requireAuth: true`)
- Вкладки (`role="tablist"`, стрелки ←/→ переключают): **Active** (pending + approved), **History** (rejected, cancelled, left, removed); счётчики на вкладках; `?tab=` в URL.
- `api('/me/memberships')`: клуб, статус-бейдж, дата, сообщение; действия Withdraw / Leave с подтверждением.
- Блок «Clubs you lead» из `api('/me/clubs')` с числом новых заявок и ссылкой в панель.

### `dashboard.js` — панель лидера (`requireAuth: true`)
- Слева список клубов из `api('/me/clubs')` с бейджем pending; `?club=&tab=` в URL. Кнопка **New club** → `<dialog>` с формой.
- Вкладки:
  - **Applications**: фильтр по статусу (по умолчанию Pending), `api('/clubs/{id}/applications?status=')`, у pending —
    Approve / Reject (`POST /applications/{id}/approve|reject`), после — обновить список и счётчики.
  - **Members**: `api('/clubs/{id}/members')` с e-mail, у участников «Remove» (confirm → `DELETE /clubs/{id}/members/{user_id}`).
  - **Settings**: та же форма клуба, `PATCH /clubs/{id}` только изменённых полей; «Delete club» (danger confirm → `DELETE`).
- Форма клуба: Name, Category (`<select>` из `getCategories()`), **Founded (year, optional)** (`type=number`, 1990…текущий),
  Description, «Open for applications». 422 → ошибки под полями, **409 → «A club with this name already exists.» под полем Name**.
- Пусто: «You don't lead any clubs yet» + «Create your first club».

### План коммитов
1. `Add club directory with search, filters and pagination`
2. `Add club page with apply, withdraw and leave`
3. `Add My clubs page with active and history tabs`
4. `Add leader dashboard: applications and members`
5. `Add club create, edit and delete forms`

### Готово, когда (ручной чек-лист, его же показываешь на демо)
- Гость: каталог, поиск «debate», фильтр Charity, Recruiting only, пагинация.
- alina: Qazaq DC → подать заявку → в My clubs «Pending» → Withdraw.
- aigerim: панель → Qazaq DC → Approve → число участников 131 → 132; Members → Remove.
- Создать клуб, изменить, закрыть набор, удалить; имя из 2 букв → ошибка под полем; дубликат имени → 409 под полем.
- Перезагрузка и перезапуск бэкенда — данные на месте. Тёмная тема, мобильная ширина, клавиатура. Консоль без ошибок.

---

## На защите тебя спросят
- Как устроены страницы и почему без фреймворка? Как страница получает данные?
- Почему `h()` и `textContent`, а не `innerHTML`? Что такое XSS?
- Что видит пользователь при загрузке, пустом списке и ошибке сети?
- Что сделано для доступности: label, `aria-live`, фокус, клавиатурные вкладки, контраст, skip-link?
- Как работает адаптивная сетка и тёмная тема?
