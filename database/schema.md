# Database design — _TODO: your app's name_

> **`schema.sql` and this file change in the same commit, and the commit says
> why.** The schema is expected to change: you will find a normalisation problem
> or an implementation constraint. That is fine. A schema that changed with no
> reason written down is not.

The diagram is in [`diagram/`](diagram/). Keep it in step with this file.

## The floor (Phase 1)

- [ ] At least **6 related tables**, designed for this problem
- [ ] A **users** table — this project has authentication (Module 7)
- [ ] At least **3 tables carrying the actual subject** of the problem
- [ ] At least **1 junction table** for a many-to-many the problem really has
- [ ] **Foreign keys** throughout, with **CASCADE** where a child should not outlive its parent
- [ ] At least **one constraint** (UNIQUE, CHECK or DEFAULT) enforcing a rule *from the problem*
- [ ] At least **one table caching API data**, so the API is not called on every page load

## Tables

| Table | What one row is | Owner | Related to |
|---|---|---|---|
| `users` | _TODO: one person who can sign in_ | _TODO_ | _TODO_ |
| _TODO_ | _TODO_ | _TODO_ | _TODO_ |
| _TODO_ | _TODO_ | _TODO_ | _TODO_ |
| _TODO_ | _TODO_ | _TODO_ | _TODO_ |
| _TODO: junction_ | _TODO_ | _TODO_ | _TODO_ |
| _TODO: API cache_ | _TODO_ | _TODO_ | _TODO_ |

## Relationships and CASCADE

_TODO: For each foreign key: what it points at, and what happens to the child
row when the parent is deleted — CASCADE, SET NULL, or RESTRICT — and why that
is right for this problem._

| Foreign key | References | On delete | Why |
|---|---|---|---|
| _TODO_ | _TODO_ | _TODO_ | _TODO_ |

## The many-to-many

_TODO: Which two things, why neither side can hold the other's id, and what the
junction table records beyond the two keys (if anything)._

## Business rules enforced by the database

_TODO: Each UNIQUE, CHECK or DEFAULT that encodes a rule from the problem, in
the problem's words. e.g. "A team cannot register twice for the same season —
UNIQUE (team_id, season_id)."_

## API cache

_TODO: Which API, what is stored, how old a cached row may get before it is
fetched again, and what the page shows when the API is down._

---

## Change log

**Newest at the bottom.** One line per change to `schema.sql`, written in the
same commit.

| Date | Change | Why |
|---|---|---|
| _TODO_ | Initial design | Phase 1 |
| 2026-10-28 | Added `areas` (spatial boundary + centroid, activities JSON, description) and `cities` (spatial point); city rows moved to `seed_data.sql` | The Georgia Outdoors map needs public-land boundaries and a city list in MySQL; the kit's layout puts tables in `schema.sql` and starting rows in `seed_data.sql` |
