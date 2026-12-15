# ER diagram

```mermaid
erDiagram
    USERS ||--o{ CLUBS : "leads (leader_id)"
    USERS ||--o{ MEMBERSHIPS : "applies (user_id)"
    CLUBS ||--o{ MEMBERSHIPS : "has (club_id, ON DELETE CASCADE)"
    USERS |o--o{ MEMBERSHIPS : "decides (decided_by_id)"

    USERS {
        int id PK
        varchar email UK "lower-cased, unique"
        varchar full_name
        varchar password_hash "Argon2id"
        enum role "student | admin"
        timestamptz created_at
        timestamptz updated_at
    }
    CLUBS {
        int id PK
        varchar name "unique on lower(name)"
        text description
        enum category "creative | music_performance | special_interest | research | leadership | debate | charity | sports | other"
        smallint founded_year "optional, 1990..current year"
        bool is_recruiting
        int leader_id FK "users.id, ON DELETE RESTRICT"
        timestamptz created_at
        timestamptz updated_at
    }
    MEMBERSHIPS {
        int id PK
        int user_id FK "users.id"
        int club_id FK "clubs.id"
        enum status "pending | approved | rejected | cancelled | left | removed"
        varchar message "optional, max 500"
        int decided_by_id FK "users.id, nullable"
        timestamptz decided_at
        timestamptz created_at
        timestamptz updated_at
    }
```

## Constraints that enforce business rules in the database

| Constraint | Rule it guarantees |
|---|---|
| `ix_users_email` (unique) | One account per e-mail. |
| `uq_clubs_name_lower` — unique index on `lower(name)` | Club names are unique regardless of letter case. |
| `uq_memberships_active_user_club` — **partial** unique index on `(user_id, club_id) WHERE status IN ('pending','approved')` | **One active application or membership per user and club**, even if two requests arrive at the same moment. Finished rows (rejected, cancelled, left, removed) do not count, so a user can apply again later. |
| `fk_memberships_club_id_clubs ... ON DELETE CASCADE` | Deleting a club deletes its applications. |
| `fk_clubs_leader_id_users ... ON DELETE RESTRICT` | A user who leads a club cannot be deleted by accident. |

## Membership status machine

```mermaid
stateDiagram-v2
    [*] --> pending: student applies
    pending --> approved: leader approves
    pending --> rejected: leader rejects
    pending --> cancelled: student withdraws
    approved --> left: member leaves
    approved --> removed: leader removes
    rejected --> [*]
    cancelled --> [*]
    left --> [*]
    removed --> [*]
```

Any other transition is rejected with **409 Conflict** (for example approving a rejected application).
