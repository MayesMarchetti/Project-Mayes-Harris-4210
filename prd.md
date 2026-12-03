# Product Requirements Document — Georgia Outdoors

> **This document is LOCKED when Phase 1 passes.** It is the contract: what we
> said we would build, for whom, and how we would know it worked. Sections 1–9
> are never edited after that to match what we actually built.
>
> When the plan and the work diverge, the divergence goes in the **issues and
> milestones**, and a dated line in **Scope changes** at the bottom of this
> file.

| | |
|---|---|
| **Team** | Mayes Marchetti (CBIS 4210) · Harris Whiddon (CBIS 4210) |
| **Phase 1 passed (PRD locked)** | _filled in once it passes_ |

---

## 1. The Problem

Deciding **where to go this weekend** to hunt, fish or hike on public land in
Georgia takes four or five websites, and none of them answers the whole
question. The question is always the same three parts:

1. **Which public land near me allows what I want to do?** Georgia DNR's
   Wildlife Resources Division lists Wildlife Management Areas one page at a
   time, and what is allowed on each — season dates, quota hunts, sign-in
   rules — is in the yearly hunting regulations guide, not on a map. Land
   managed by someone else (the Forest Service's Oconee National Forest,
   Georgia Power's Lake Sinclair access, county parks) is on other sites
   entirely. Around Milledgeville that is six separate public areas within 25
   miles — Oconee Greenway Park (0.9 mi), Bartram Forest WMA (5.7 mi), Lake
   Sinclair Boat Ramp (8.8 mi), B. F. Grant WMA (17.2 mi), Cedar Creek WMA
   (18.4 mi) and Oconee WMA (21.0 mi) — and no single site shows them together
   or says which allow fishing (two of the six).
2. **Is it worth going on Saturday?** That means a weather app — whose
   forecast is for a town, not for the middle of a 40,000-acre WMA — and, for
   fishing, the USGS Water Dashboard. On the Oconee the river check matters
   more than most: below Sinclair Dam the flow is set by Georgia Power's
   hydropower releases as well as by rain, so the river can rise within hours
   on a dry day. The gauge directly below the dam (USGS-02222510) shows it; a
   weather app cannot.
3. **Where were the good spots?** The places we liked live in Google Maps pins
   with no notes, in a group chat's scroll-back, or in memory — none of which
   records what we did there or which part of the WMA was good.

The cost is time and wasted trips: by our estimate 15–25 minutes of
tab-switching before each outing (issue #12 measures it), and the occasional
drive to a river that is high and muddy, which one look at the right gauge
would have shown.

## 2. Who Has It

**We do — Mayes Marchetti and Harris Whiddon**, CBIS 4210 students at Georgia
College in Milledgeville who hunt, fish and hike on public land within about
an hour of campus: the WMAs above, Lake Sinclair and the Oconee River, and
Oconee National Forest (39 miles). We plan these trips ourselves, on our
phones, with friends in a group chat, so we know the current process
first-hand, step by step — and we will be the first people to run the success
test.

## 3. What They Do Today

For a typical Saturday trip, today, on a phone:

1. **Georgia DNR Wildlife Resources** (georgiawildlife.com): find the WMA
   list, open each nearby WMA's page, then check the regulations guide for
   that WMA's dates and rules. Anyone 16–64 without a hunting or fishing
   licence also needs a Georgia Outdoor Recreation Pass to use a WMA, bought
   separately on Go Outdoors Georgia.
2. **The other land managers' sites**: the Forest Service for Oconee National
   Forest, Georgia Power for Lake Sinclair access. Each has its own map in its
   own format.
3. **Google Maps**: paste each candidate in to see how far it is and which
   road reaches it. Google Maps does not show WMA boundaries, so it is easy to
   be unsure whether a pull-off is inside the area.
4. **A weather app**, for Milledgeville or Eatonton rather than the area.
5. **USGS Water Dashboard** (for fishing): pan a national map to the right
   river, find a gauge, and read its flow — with no indication of what is
   normal for that gauge this week.
6. **Text the group** a link, and drop a **Google Maps pin** to remember it.

**Why that is not good enough:** no step knows about the others. The DNR site
does not know the forecast, the weather app does not know where the WMA is,
the USGS map does not know which gauge matters for which area, and the pins
have no notes and no activities. Every trip starts the search from zero, and
the river check — the slowest step, and the one only USGS can answer — is the
one most often skipped.

## 4. Success Test

**Starting from the home page on a phone, one of us can pick a public area
within 25 miles of Milledgeville that allows fishing, and see its forecast for
the weekend and the current flow of its nearest river gauge — in under two
minutes, without opening any other website.** We time it against the current
six-step routine above (measured first, in issue #12, before Module 7) and both of us
must pass it on the live site.

## 5. Target Users

| Who | What they need | Signs in? | Allowed to do |
|---|---|---|---|
| **A visitor** — anyone planning a trip, including us before signing in | Find public land by city, distance and activity; read an area's details, forecast and river conditions | No | Everything read-only: the map, search, area pages |
| **A member** — one of us, or a friend we plan with, with an account | All of the above, plus keep a list of saved areas with a personal note on each | Yes, email and password | Save and un-save areas, edit their own notes, see their own saved list. Never another member's list |

There is no admin role in Core. The public-lands data is loaded by the
pipeline, not edited in the app.

## 6. Scope: Core and Nice-to-have

**Core** is what the application *is* — without these the problem in section 1
is not solved. **Nice-to-have** makes it better.

### Core

| # | Feature | Owner | Done when |
|---|---|---|---|
| C1 | **Statewide public-lands data on the live site.** Every PAD-US and Georgia DNR area open to the public is loaded, each tagged hunting / fishing / hiking through the `area_activities` table | Mayes | (a) On the live site, choosing "All of Georgia" with all three activities on lists **at least 300 areas** (391 were loaded on 2026-11-04), and the count on the page matches `SELECT COUNT(*) FROM areas` on the server. (b) Cedar Creek Wildlife Management Area appears with **Hunting** and **Fishing** listed, Lake Sinclair Boat Ramp with **Fishing**, and Oconee National Forest with **Hunting** and **Hiking** — read from `area_activities`, not the old JSON column. (c) Turning an activity off removes every area that has only that activity, without reloading the page |
| C2 | **Search by city, distance and activity.** *As a visitor, I pick a city, a radius and which activities I want, so that I only see land I can actually use.* | Mayes | (a) Choosing **Milledgeville, 25 miles, Fishing only** shows only areas tagged fishing, and every one in the list says a distance of 25 miles or less. (b) Changing the radius to 50 shows more areas, never fewer. (c) A city with no matching areas in range shows "No areas match — try a larger radius" instead of a blank list. (d) On a phone-width screen the filters open from a menu button and the map stays usable |
| C3 | **Area page.** *As a visitor, I open one area and see everything I need to decide on it.* `/areas/<id>` | Mayes | (a) Clicking an area in the list or on the map opens its own page showing name, managing agency, county, acres, activities, description, a working **Directions** link that opens Google Maps at the area, and the agency's website. (b) The page's URL can be texted to someone and opens the same area for them without signing in. (c) `/areas/999999` shows the site's "not found" page, not an error |
| C4 | **Accounts.** *As a member, I sign up and sign in so my saved areas are mine.* | Harris | (a) A new person can register with an email and a password of at least 8 characters, is signed in straight away, and sees "Signed in as &lt;email&gt;" in the navbar. (b) They can log out and log back in with the same password; a wrong password says "Email or password is incorrect" without saying which. (c) Registering an email that already has an account says so, and creates no second account. (d) In the `users` table the password column holds a hash, never the password |
| C5 | **Weekend forecast on the area page** (weather.gov). *As a visitor, I see the forecast for the area itself, not the nearest town.* | Harris | (a) Every area page shows the next **6 forecast periods** for the area's centre point — period name, temperature, chance of rain, and the short forecast — with an "as of" time. (b) Reloading the same area within an hour shows the **same "as of" time** (it came from `weather_forecasts`, not a new call). (c) If weather.gov does not answer, the rest of the page still loads and the panel says "Forecast unavailable right now" |
| C6 | **River conditions and flow chart on the area page** (USGS Water Data). *As someone going fishing, I see whether the nearest river is up or down this week.* | Harris | (a) An area with a USGS stream gauge within 15 miles shows the gauge's name, its distance from the area, current flow in cubic feet per second, gage height in feet, and the reading time. (b) Below it, a **line chart of the last 7 days of flow**, so a person can see whether the river is rising or falling. (c) An area with no gauge within 15 miles says "No river gauge within 15 miles" instead of an empty panel. (d) If USGS does not answer, the page shows the last cached reading labelled with its time, or "River data unavailable right now" if there is none |
| C7 | **Saved areas.** *As a member, I save the places I like with a note, so I stop losing them in map pins.* `/my-areas` | Harris | (a) A signed-in member sees a **Save** button on an area page; after pressing it, the area appears on **My areas** with the note they typed. (b) Saving the same area twice does not make a second row; the button says **Saved** instead. (c) They can edit the note and remove the area. (d) A visitor who is not signed in and visits `/my-areas` is sent to the login page. (e) Member A never sees member B's saved areas |

### Nice-to-have

| # | Feature | Owner |
|---|---|---|
| N1 | **"Good to go" badge** on each saved area on My areas, combining the forecast (rain chance under 40%) and the river (flow below that gauge's 7-day median), so the whole list can be checked at a glance on Friday night | Harris |
| N2 | **Trip log**: record a date, an activity and notes against an area ("caught 4 bass below the dam"), and see a history per area | Harris |
| N3 | **Boundary drawn on the area page**, with the nearest gauge marked on the same mini-map | Mayes |
| N4 | **Filter by managing agency and minimum acreage** on the map | Mayes |
| N5 | **Hunting season dates** per WMA from the DNR regulations, shown on the area page | Mayes |
| N6 | **Share a saved list** with a friend through a read-only link | Harris |
| N7 | **Sunrise and sunset** on the area page, from the `astronomicalData` weather.gov already returns, for legal shooting light | Harris |

Every row here becomes at least one GitHub issue, in the **Core** or
**Nice-to-have** milestone to match.

### Out of scope, on purpose

| Out | Why |
|---|---|
| Hunting and fishing **licence purchase**, or any payment | Payments are out of scope for this course, and the DNR already sells licences; we would only link to it |
| **Live** updating (push alerts when the river changes) | Real-time updates are the riskiest kind of feature on a 256 MB server; a cached reading at page load answers the question |
| **Editing area data in the app** (admin screens) | The data comes from PAD-US and DNR through the pipeline; hand edits go in SQL (`description_source = 'manual'`) and are rare |
| **Turn-by-turn directions** in our app | Google Maps already does it; a Directions link to it is enough |
| **Private land, leases and hunting clubs** | Not public data, and not our problem — we hunt public land |
| **States other than Georgia** | The pipeline, the cities and the success test are all Georgia; a second state is a second data project |
| **Social features** (comments, ratings, friends) | Moderation work with no bearing on the success test |
| **A native phone app** | A responsive website meets the success test on a phone |

## 7. Who Owns What

Divided so each partner can build without waiting on the other: Mayes's work
is the areas data and the pages that show it; Harris's work is everything
about a person (accounts, saved areas) and everything fetched from an API.
They meet at one place — the area page — through two template blocks Harris
fills in (see CLAUDE.md).

| Partner | Owns |
|---|---|
| **Mayes Marchetti** (@MayesMarchetti) | `blueprints/areas.py` (map API routes and the `/areas/<id>` page); `templates/index.html`, `templates/area.html`; `static/js/`; the `areas`, `cities`, `activities` and `area_activities` tables; the data pipeline in `pipeline/` and loading its data onto the live database. Core C1, C2, C3 |
| **Harris Whiddon** (@whiddonharris-svg) | `blueprints/auth.py` (register, login, logout); `blueprints/saved.py` (`/my-areas`, save / edit / remove); `blueprints/conditions.py` (the weather.gov and USGS integrations); `templates/auth/`, `templates/my_areas.html`, `templates/_conditions.html`; the `users`, `saved_areas`, `weather_forecasts`, `river_gauges` and `river_readings` tables. Core C4, C5, C6, C7 |
| **Shared** | `app.py`, `templates/base.html`, `database/schema.sql`, `database/schema.md`, `prd.md`, `CLAUDE.md`, `README.md` — changed only through a pull request the other partner reviews and merges |

## 8. Data and APIs

**Database:** nine tables in MySQL 8. The full design is in
[`database/schema.md`](database/schema.md); the diagram is
[`database/diagram/schema.png`](database/diagram/schema.png). `areas` is one
public area with its boundary and centre point; `activities` is the three
activities; **`area_activities`** is the many-to-many between them (an area
allows several activities, and an activity is allowed on hundreds of areas),
recording which rule tagged it. `cities` are the search starting points, and a
member's `users.home_city_id` points at one. **`saved_areas`** is the
many-to-many between `users` and `areas`, carrying the member's note.
`weather_forecasts` caches one weather.gov forecast per area. `river_gauges`
caches USGS stream gauges and their locations, and `river_readings` caches
each gauge's readings for the chart. Deleting an area cascades to its activity
tags, its saves and its forecast; deleting a user cascades to their saves.

**External APIs:**

| API | What we get from it | Key? Env var name | When it fails or rate-limits | Table that caches it |
|---|---|---|---|---|
| **weather.gov** (National Weather Service API) | For an area's centre point: `/points/{lat},{lon}` gives the forecast grid, then `/gridpoints/{office}/{x},{y}/forecast` gives 14 forecast periods (name, temperature, rain chance, short forecast). Also sunrise/sunset (N7) | No key. Requires a `User-Agent` header naming the app, set in code | Timeout of 5 seconds. On an error or timeout the page renders without the forecast and says "Forecast unavailable right now". Cached forecasts are reused for **1 hour**, so a busy page calls it at most once an hour per area. No published rate limit; NWS asks for caching, which this is | `weather_forecasts` (one row per area: grid, forecast JSON, `fetched_at`) |
| **USGS Water Data API** (`api.waterdata.usgs.gov`, OGC API) | `monitoring-locations` with a `bbox` finds stream gauges near an area; `latest-continuous` gives current flow (parameter `00060`, ft³/s) and gage height (`00065`, ft); `continuous` with `time=P7D` gives 7 days of 15-minute readings for the chart | No key. (USGS offers an optional api.data.gov key for higher limits; at one call per area per hour we do not need one, so the app reads no variable for it) | Timeout of 5 seconds. Gauges are fetched **once per area** and stored; readings are reused for **1 hour**. On an error the page shows the last cached reading with its time, or "River data unavailable right now". A `429` is treated as an error, and the cache covers it | `river_gauges` (location, name) and `river_readings` (one row per gauge per hour) |

**How the two work together:** they answer the two halves of "is it worth
going on Saturday?" for **the same point on the map** — the area's centroid
from our `areas` table. weather.gov says what the sky will do there; USGS says
what the nearest river is doing now and over the week, which is the result of
the rain that already fell. Rain in the forecast plus a rising river means a
blown-out fishing trip; together on one page they replace steps 3 and 4 of
section 3, and in N1 they combine into one "good to go" badge.

**Proof each one answers.** Called on 2026-11-04 with
`.claude/skills/check-apis/scripts/check_apis.py` (all four calls returned
200), for Oconee National Forest near Milledgeville (33.08, −83.23), and USGS
gauge 02223000, the Oconee River at Milledgeville.

<details><summary>weather.gov — /points/33.08,-83.23 (trimmed)</summary>

```json
{
  "properties": {
    "gridId": "FFC",
    "gridX": 96,
    "gridY": 61,
    "forecast": "https://api.weather.gov/gridpoints/FFC/96,61/forecast",
    "timeZone": "America/New_York",
    "astronomicalData": {
      "sunrise": "2026-11-04T06:53:55-05:00",
      "sunset": "2026-11-04T17:39:03-05:00"
    }
  }
}
```

</details>

<details><summary>weather.gov — /gridpoints/FFC/96,61/forecast (trimmed to 2 of 14 periods)</summary>

```json
{
  "updateTime": "2026-11-04T16:37:23+00:00",
  "periods": [
    {
      "number": 1,
      "name": "This Afternoon",
      "startTime": "2026-11-04T12:00:00-05:00",
      "temperature": 81,
      "temperatureUnit": "F",
      "windSpeed": "5 to 10 mph",
      "probabilityOfPrecipitation": { "unitCode": "wmoUnit:percent", "value": 84 },
      "shortForecast": "Chance Showers And Thunderstorms"
    },
    {
      "number": 2,
      "name": "Tonight",
      "startTime": "2026-11-04T18:00:00-05:00",
      "temperature": 65,
      "temperatureUnit": "F",
      "windSpeed": "0 to 5 mph",
      "probabilityOfPrecipitation": { "unitCode": "wmoUnit:percent", "value": 75 },
      "shortForecast": "Showers And Thunderstorms"
    }
  ]
}
```

</details>

<details><summary>USGS — monitoring-locations near Milledgeville (bbox, trimmed to 3 of 5)</summary>

```json
[
  { "id": "USGS-02222248", "monitoring_location_name": "LITTLE RIVER AT US 441, NEAR MILLEDGEVILLE, GA", "coordinates": [-83.3296, 33.1679] },
  { "id": "USGS-02222510", "monitoring_location_name": "OCONEE RIVER BELOW DAM NEAR MILLEDGEVILLE, GA", "coordinates": [-83.2018, 33.1371] },
  { "id": "USGS-02222720", "monitoring_location_name": "CHAMPION CREEK NEAR MILLEDGEVILLE, GA", "coordinates": [-83.1888, 33.1165] }
]
```

</details>

<details><summary>USGS — latest-continuous for USGS-02223000 (trimmed)</summary>

```json
[
  { "monitoring_location_id": "USGS-02223000", "parameter_code": "00060", "time": "2026-11-04T17:45:00+00:00", "value": "365", "unit_of_measure": "ft^3/s", "approval_status": "Provisional" },
  { "monitoring_location_id": "USGS-02223000", "parameter_code": "00065", "time": "2026-11-04T17:45:00+00:00", "value": "7.15", "unit_of_measure": "ft", "approval_status": "Provisional" }
]
```

The `continuous` collection with `time=P7D` returned 671 fifteen-minute flow
readings for the same gauge (317 ft³/s on 28 October to 365 ft³/s on
4 November) — the data behind the C6 chart.

</details>

**The chart:** C6's line chart of the last 7 days of river flow, drawn with
Chart.js (loaded from a CDN in the template, no Python package) from
`river_readings`.

## 9. Non-Functional Requirements

- **Security.** Passwords are hashed with Werkzeug's `generate_password_hash`
  (already installed with Flask) and never stored or logged in plain text.
  Every route that changes data (save, edit note, remove, logout) requires a
  signed-in member and a `POST`; a member can only change their own rows, and
  every such query includes `WHERE user_id = <the signed-in user>`.
  `FLASK_SECRET_KEY` and `DATABASE_URL` live only in environment variables —
  never in a committed file. All SQL uses `%s` placeholders.
- **When an API is down.** Neither API is allowed to break a page. Each call
  has a 5-second timeout; failures show a sentence in that panel and the
  last cached value if there is one (C5, C6).
- **Bad input.** A radius, city or activity outside the allowed values returns
  a clear message, not a 500 (the map routes already validate these). An
  unknown area id is a 404 page.
- **Phone first.** The success test is run on a phone. Every Core page works at
  375 px wide; the map's filters slide out from a menu button.
- **Accessibility.** Activities are shown as text as well as colour; form
  fields have labels; the chart has a text summary ("Flow is rising: 317 →
  365 ft³/s this week") for screen readers.
- **The class server.** A 256 MB container with half a CPU. Boundaries are
  simplified by the pipeline before they are stored, the map loads polygons
  only for the visible area (capped), and the pipeline's heavy packages
  (geopandas, shapely) run on a laptop, never on the server.
- **Data honesty.** Activity tags are rule-based and marked "likely"; the site
  says to check the managing agency's regulations before going.

---

## Scope changes after Phase 1

**Append only, newest at the bottom.** The sections above stay as they were when
Phase 1 passed. Each line says what changed, why, and the issue that carries it.

| Date | Change | Why | Issue |
|---|---|---|---|
| 2026-11-30 | **Added Nice-to-have N8, Personal pins** (owner: Mayes). A signed-in member drops a pin on an exact spot on the map with their own description of what they did there; pins are private to that member and kept in a new `pins` table (user → pins, CASCADE). Depends on C4 | Section 3 names Google Maps pins with no notes as part of the problem. C7 notes a whole area and N2 logs trips against an area, but neither records a single spot within one. Nice-to-have, so Core C1–C7 still come first | #24 |
| 2026-11-30 | **C4 Accounts moves from Harris to Mayes**, with Harris's agreement: `blueprints/auth.py`, `templates/auth/` and the `users` table. C4's Done when is unchanged. Harris keeps C5–C7 | Mayes needs accounts in place to build N8 (personal pins), and Harris keeps the conditions panels and saved areas | #7 |
| 2026-12-02 | **C6 finds and reads USGS gauges differently from section 8**, with Mayes's agreement in review on #30. (1) Gauges near an area come from `time-series-metadata` (bbox, `parameter_code=00060`, reported in the last 30 days), and `monitoring-locations` is used only for their names. (2) The current flow and gage height are the latest of the 7 days from `continuous?time=P7D` (one call for both `00060` and `00065`), not a separate `latest-continuous` call. (3) An area's box is searched when no saved gauge is within 15 miles, not once per area. C6's Done when and the tables are unchanged | (1) `monitoring-locations` returns every kind of station: around Milledgeville 5 sites, only 1 of which measures flow, so the nearest site was often a creek station with no flow and the panel would be empty. (2) The 7-day call already holds the latest reading, so a second call adds nothing. (3) is a shortcut with a known gap (a closer gauge can be missed), tracked as a bug | #9, #33 |
| 2026-12-03 | **C4 Accounts gains update and delete** (owner: Mayes). On `/account` a member changes their home city (`users.home_city_id`, already in the schema) and can delete their account after typing their password; their saved areas, trips and pins go with it (CASCADE). C4's register, log in and log out Done when are unchanged; no table or column is added | Phase 7 asks for full create, read, update and delete on three of our tables. `saved_areas` (C7) and `trips` (N2) are two, and `pins` (N8, #41) is the third; `users` is a fourth | #39 |
| 2026-12-03 | **N8 Personal pins moves from Mayes to Harris**, agreed with Mayes in class: a new `pins` table, `blueprints/pins.py` and a **My pins** page (`/my-pins`) with its own map. Mayes's main map (`index.html`, `static/js/`) is not changed. N8's Done when is unchanged, read as "the map on My pins" | Phase 2 requires full create, read, update and delete on three of our own tables. `saved_areas` (C7) and `trips` (N2, #31) are two; pins is the third. Harris builds it so Mayes can finish C2 and the seed data. Its own page keeps it in Harris's files | #24 |
| 2026-12-03 | **C1's count check is against tagged areas, not every row in `areas`** (owner: Mayes). Done when (a) now reads: choosing "All of Georgia" with all three activities on lists at least 300 areas, and the count on the page matches `SELECT COUNT(DISTINCT area_id) FROM area_activities` on the server, the areas with at least one activity. Areas the pipeline could not tag stay in `areas` (their `/areas/<id>` page still works) but are not on the map. (b) and (c) are unchanged; no table or column changes | Checked on the live database on 2026-12-03: the page shows 391, `COUNT(DISTINCT area_id) FROM area_activities` is 391, but `COUNT(*) FROM areas` is 2035. The pipeline loaded every public area (2035) and tagged 391 with hunting, fishing or hiking; the other 1644 are mostly local parks (1528). Section 6 assumed every loaded area is tagged ("391 were loaded"). The map is meant to show places to hunt, fish or hike, so it lists only tagged areas | #44 |
