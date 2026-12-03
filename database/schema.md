# Database design — Georgia Outdoors

> **`schema.sql` and this file change in the same commit, and the commit says
> why.** The schema is expected to change. A schema that changed with no reason
> written down is not fine.

The diagram is [`diagram/schema.png`](diagram/schema.png). Keep it in step with
this file.

## The floor (Phase 1)

- [x] At least **6 related tables**, designed for this problem — nine
- [x] A **users** table — `users`
- [x] At least **3 tables carrying the actual subject** — `areas`, `activities`, `cities`
- [x] At least **1 junction table** — `area_activities` (areas ↔ activities) and `saved_areas` (users ↔ areas)
- [x] **Foreign keys** throughout, with **CASCADE** where a child should not outlive its parent
- [x] At least **one constraint** enforcing a rule *from the problem* — see "Business rules"
- [x] At least **one table caching API data** — `weather_forecasts`, `river_gauges`, `river_readings`

## Tables

| Table | What one row is | Owner | Related to |
|---|---|---|---|
| `areas` | One public area in Georgia — a WMA, national forest tract, state park, Corps lake parcel — with its simplified boundary, centre point, agency, county, acres and description. Filled by the pipeline from PAD-US and Georgia DNR data | Mayes | Has many `area_activities`, `saved_areas`; has one `weather_forecasts` |
| `cities` | One Georgia city a search can start from, with its location | Mayes | Is the home city of many `users` |
| `activities` | One of the three things a person can do on public land: hunting, fishing, hiking | Mayes | Has many `area_activities` |
| `area_activities` | **Junction.** "This area allows this activity", with the pipeline rule that decided it and how sure we are | Mayes | Belongs to one `areas` and one `activities` |
| `users` | One member who can sign in: email, password hash, and an optional home city | Mayes (from Harris, 2026-11-30) | Has many `saved_areas`; belongs to one `cities` (optional) |
| `saved_areas` | **Junction.** "This member saved this area", with their own note | Harris | Belongs to one `users` and one `areas` |
| `weather_forecasts` | **API cache.** The latest weather.gov forecast for one area's centre point | Harris | Belongs to one `areas` (one-to-one) |
| `river_gauges` | **API cache.** One USGS stream gauge: its id, name and location | Harris | Has many `river_readings`; linked to areas by distance, not a key |
| `river_readings` | **API cache.** One hourly reading of one gauge: flow and gage height | Harris | Belongs to one `river_gauges` |

## Relationships and CASCADE

| Foreign key | References | On delete | Why |
|---|---|---|---|
| `area_activities.area_id` | `areas.id` | **CASCADE** | A tag says something about an area. If the area is gone (dropped from PAD-US on a re-import), "it allows fishing" is about nothing |
| `area_activities.activity_id` | `activities.id` | **RESTRICT** | Deleting "fishing" would silently untag hundreds of areas. That should be impossible, not easy |
| `users.home_city_id` | `cities.id` | **SET NULL** | If a city is removed from the dropdown, the member keeps their account; the map just opens statewide |
| `saved_areas.user_id` | `users.id` | **CASCADE** | A member's saved list is theirs. When the account goes, so does the list |
| `saved_areas.area_id` | `areas.id` | **CASCADE** | A save of an area that no longer exists would show a broken row on My areas |
| `weather_forecasts.area_id` | `areas.id` | **CASCADE** | A cached forecast for a deleted area is never shown again |
| `river_readings.gauge_id` | `river_gauges.id` | **CASCADE** | Readings without their gauge have no name or location to show |

**Why there is no key between `areas` and `river_gauges`.** "The nearest gauge
within 15 miles" is a question about distance, and a gauge cached for one area
is often the nearest for its neighbours too. Storing a link would mean
recomputing it for every area whenever a new gauge is cached. Instead C6 asks
MySQL: `ORDER BY ST_Distance_Sphere(g.location, a.centroid) LIMIT 1`, which
the spatial index on `river_gauges.location` makes fast, and which is always
current.

## The many-to-many

**`area_activities` — areas ↔ activities.** Cedar Creek WMA allows hunting and
fishing; fishing is allowed on hundreds of areas. Neither side can hold the
other's id: an area would need a column per activity, and an activity would
need a list of hundreds of areas. The junction also records **`rule`** — which
pipeline rule tagged it (for example `land_type:Wildlife Management Area`) — and
**`confidence`** (`likely` until someone checks the agency's regulations,
then `confirmed`). That is what lets the area page say *why* an area is listed
for fishing.

Until Core C1 the same facts were in a JSON column, `areas.activities`, which
the map read with `JSON_OVERLAPS`. A JSON list cannot be joined, indexed or
constrained (nothing stops `"fihsing"`), and cannot carry a rule per activity.
C1 moved the map and the pipeline onto `area_activities` and dropped
`activities`, `activity_confidence` and `activity_rules` from `areas` (change
log, 2026-11-30).

**`saved_areas` — users ↔ areas.** A member saves many areas; an area is saved
by many members. The junction carries the member's **`note`** ("park at the
north gate, deer sign along the creek") and when they saved it — the two
things a Google Maps pin does not hold.

## Business rules enforced by the database

| Rule, in the problem's words | Constraint |
|---|---|
| A member cannot save the same area twice | `PRIMARY KEY (user_id, area_id)` on `saved_areas` |
| One account per email address | `UNIQUE (email)` on `users` |
| An area is listed for an activity once, however many rules matched | `PRIMARY KEY (area_id, activity_id)` on `area_activities` |
| An activity tag is only a guess until someone checks it | `confidence ENUM('likely','confirmed') DEFAULT 'likely'` |
| A re-import updates an area instead of duplicating it | `UNIQUE (source_key)` on `areas` |
| A gauge has one reading per time, so a re-fetch updates rather than doubling the chart | `UNIQUE (gauge_id, reading_time)` on `river_readings` |
| A saved area with no note shows an empty note, not "None" | `note ... NOT NULL DEFAULT ''` on `saved_areas` |

There is deliberately **no** `CHECK (flow_cfs >= 0)`: Georgia's tidal gauges
on the lower Savannah and Altamaha rivers report negative flow when the tide
runs upstream, and that is a real reading.

## API cache

| | weather.gov → `weather_forecasts` | USGS → `river_gauges` | USGS → `river_readings` |
|---|---|---|---|
| **Stored** | The grid (`grid_id`, `grid_x`, `grid_y`) from `/points`, so the second visit skips that call; the forecast `periods` JSON; weather.gov's `updateTime` | Each gauge's USGS id, name and location, from `monitoring-locations` with a bbox around the area | Hourly flow (`00060`) and gage height (`00065`) for 7 days, from `continuous` with `time=P7D`; latest from `latest-continuous` |
| **How old it may get** | 1 hour (`fetched_at`), then fetched again on the next page view | Never re-fetched; gauges rarely move. A bbox is searched once per area | 1 hour; rows older than 8 days are deleted when a gauge is refreshed, so the table stays near 170 rows per gauge |
| **When the API is down** | The cached row is shown with its "as of" time if there is one; otherwise "Forecast unavailable right now". The rest of the page is unaffected | Areas with no cached gauge say "River data unavailable right now" | The last cached reading and chart, labelled with its time; otherwise "River data unavailable right now" |

Every call has a 5-second timeout, so a slow API delays the page by at most
five seconds and never crashes it.

---

## Change log

**Newest at the bottom.** One line per change to `schema.sql`, written in the
same commit.

| Date | Change | Why |
|---|---|---|
| 2026-10-28 | Initial tables: `areas` (spatial boundary + centroid, activities JSON, description) and `cities` (spatial point); city rows moved to `seed_data.sql` | The Georgia Outdoors map needs public-land boundaries and a city list in MySQL; the kit's layout puts tables in `schema.sql` and starting rows in `seed_data.sql` |
| 2026-11-04 | Phase 1 design: added `activities`, `area_activities`, `users`, `saved_areas`, `weather_forecasts`, `river_gauges`, `river_readings`; seeded `activities`. `areas.activities` JSON marked for removal | Phase 1: the problem needs accounts with saved areas (C4, C7), forecasts and river readings cached from weather.gov and USGS (C5, C6), and activity tags that can be joined and explained (C1) |
| 2026-11-30 | Dropped `areas.activities`, `areas.activity_confidence` and `areas.activity_rules`. `area_activities` is now the only record of which activities an area allows: the map routes and `pipeline/build_db.py` read and write it. The live database was filled once from the old JSON column before the drop | Core C1: tags can now be joined, filtered with an index and explained by their `rule`, and a misspelt activity is impossible because `activity_id` is a foreign key |
| 2026-12-02 | Removed the kit's `examples` table and its seed rows (#13). It was never in the diagram, so the diagram is unchanged | It was the kit's demo, not part of Georgia Outdoors; the Examples page and blueprint came out in the same commit |
