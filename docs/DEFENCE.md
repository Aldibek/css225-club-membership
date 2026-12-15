# Defence plan (15 minutes)

Before the slot: start PostgreSQL and the app, run `python -m scripts.seed --reset`,
open three browser windows (normal + private) and log in as **aigerim** (leader), **alina** (student)
and keep one logged out. Open the repository and the slides.

## 0–2 min · Problem and architecture (Student 4)
- Students cannot easily find clubs; leaders manage applications in chats and spreadsheets.
- Users: students, club leaders, admin.
- Architecture slide: Browser → FastAPI (routers → services) → SQLAlchemy → PostgreSQL. JWT auth, Argon2.

## 2–7 min · Live demo (Student 3 drives)
1. Logged out: directory of real SDU clubs (Speaking Club 142 members, Qazaq DC 131…), search "debate", filter *Charity*, *recruiting only*. Show that data comes from `/api/clubs` (DevTools → Network).
2. **alina**: open *Qazaq DC* (she was rejected) → apply again with a message → *My clubs* shows *Pending*.
3. **aigerim**: *Leader dashboard* → *Qazaq DC* → approve alina, reject another → member count 131 → 132.
4. **alina**: club page now shows *You're a member* → member list.
5. CRUD: aigerim creates a club, edits the description, closes recruitment, deletes it.
6. Persistence: restart the backend (`Ctrl+C`, run again), reload → data is still there.
7. Rejected actions:
   - alina applies to the same club again → **409** toast.
   - In Swagger, with alina's token, `POST /api/applications/{id}/approve` for another club → **403**.
   - Create a club with a 2-letter name → **422** message under the field.

## 7–13 min · Individual explanations (≈1.5 min each)

| Student | Be ready to explain |
|---|---|
| 1 — Database | ERD, why `memberships` keeps history, the **partial unique index** for one active application, `ON DELETE CASCADE` vs `RESTRICT`, Alembic upgrade/downgrade, test DB isolation. |
| 2 — Backend | Layers (router → service → model), `ensure_can_manage_club`, the status machine and 409s, `SELECT … FOR UPDATE`, Argon2 + JWT, why the role is read from DB and not from the token or body. |
| 3 — Frontend | Page structure, `h()` helper with `textContent` (XSS), responsive grid, accessibility (labels, `aria-live`, focus, keyboard tabs), dark theme. |
| 4 — Integration | `api.js`: token header, status checks, 401 → logout, 422 → field errors; loading / empty / error states; README and setup. |

### Trace one action end to end (everyone should know this)
*Leader clicks **Approve***:
1. `dashboard.js` → `api('/applications/12/approve', {method: 'POST'})` adds `Authorization: Bearer …`.
2. FastAPI route `routers/applications.py::approve`; `get_current_user` decodes the JWT and loads the user from PostgreSQL (401 if invalid).
3. `membership_service.decide` locks the row (`FOR UPDATE`), loads the club, `ensure_can_manage_club` (403 if not the leader), checks `status == pending` (409 otherwise).
4. Sets `status=approved`, `decided_by_id`, `decided_at`, commits.
5. Response `200` with `MembershipRead` JSON → toast → `refreshAfterChange()` re-fetches `/me/clubs` and the list → DOM updated.

### A real problem we investigated and fixed
- E-mail validation rejected our first demo domain (`.test` is a special-use domain for `email-validator`), so demo logins failed with 422. We switched demo data to `example.com` and made the login schema accept any e-mail string (it only compares with stored values).
- Case-insensitive club names: the first version of the index was written as `lower('name')`, a string literal, so PostgreSQL would have indexed a constant and allowed only one club in total. We noticed it by printing the generated DDL and fixed it to `lower(name)` (the column).
