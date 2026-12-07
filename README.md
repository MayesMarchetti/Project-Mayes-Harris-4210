<!--
  This top block is yours: fill it in from prd.md in Phase 1 and keep it true to
  the end. It is graded in every phase. "Working on it", below the line, is the
  kit's setup guide — keep the parts that still apply.
-->

# Georgia Outdoors

**Video:** <https://youtu.be/bbuHpXessbE>, with captions: the problem, one trip planned start to finish on the live site, and each partner's component

**Live:** <https://iscs2.gcsu.edu:7247/> · health check: <https://iscs2.gcsu.edu:7247/healthz>

![The Georgia Outdoors map on a laptop: Georgia's public land clustered on the map, with the city, distance, activity, agency and size filters in the sidebar](docs/screenshots/00-desktop-map.jpg)

**Demo login:** `demo@georgia-outdoors.example` / `outdoors-demo-2026`. This is a
public demo account from `database/seed_data.sql`, not a secret: sign in to see
**My areas**, **My pins** and the trip log on an area page (try Cedar Creek WMA)
already in use. Anything you change there may be reset when the seed file is
loaded again.

A map of Georgia's public land where you can hunt, fish or hike — and, for any
one area, its weekend forecast and the current flow of its nearest river, on
one page.

**Who it is for, and why.** We — Mayes and Harris — plan weekend trips on
public land around Milledgeville. Deciding where to go today means the Georgia
DNR's WMA pages and regulations PDF, Google Maps, a weather app for the nearest
town, and the USGS Water Dashboard for the river, none of which knows about the
others; the river check is the one that gets skipped and the one that ruins a
fishing trip. Georgia Outdoors puts the land, the activities, the forecast for
that spot and the nearest river gauge in one place, and lets a signed-in member
keep a list of saved areas with notes.

**How we will know it worked:** on a phone, one of us picks a fishing area
within 25 miles of Milledgeville and sees its weekend forecast and nearest
river flow in under two minutes, without opening any other website.
([`prd.md`](prd.md) sections 1–4.)

## Team

| Partner | GitHub | Owns | Live app |
|---|---|---|---|
| Mayes Marchetti (CBIS 4210) | [@MayesMarchetti](https://github.com/MayesMarchetti) | **The areas and the map.** `blueprints/areas.py` (map API routes and the `/areas/<id>` page), `templates/index.html`, `templates/area.html`, `static/js/`, the data pipeline in `pipeline/`, accounts in `blueprints/auth.py` and `templates/auth/` (register, log in, log out, and `/account` to change home city or delete the account); tables `areas`, `cities`, `activities`, `area_activities`, `users`. Core C1–C4 and Nice-to-have N3 and N4 | <https://iscs2.gcsu.edu:7247/> |
| Harris Whiddon (CBIS 4210) | [@whiddonharris-svg](https://github.com/whiddonharris-svg) | **People and conditions.** `blueprints/saved.py` (`/my-areas`), `blueprints/conditions.py` (weather.gov and USGS integrations), `blueprints/trips.py` (trip log), `blueprints/pins.py` (My pins), `templates/my_areas.html`, `templates/_conditions.html`, `templates/trip_edit.html`, `templates/my_pins.html`; tables `saved_areas`, `trips`, `pins`, `weather_forecasts`, `river_gauges`, `river_readings`. Core C5–C7, Nice-to-have N1, N2 and N8 | <https://iscs2.gcsu.edu:7247/> (the same team app) |

The team has **one** Dokku app, `martin-marchetti-project`, created by Mayes;
both partners deploy the same commit of `main` to it. Shared files (`app.py`,
`templates/base.html`, `database/schema.sql`, the documents) change only
through a pull request the other partner reviews.

### Pull requests that built each component

| Partner | Pull request | What it built |
|---|---|---|
| Mayes | #21, #22 | Phase 1: the map on the class kit, the PRD, schema and diagram |
| Mayes | #25 | Scope changes: N8 pins added; C4 moved to Mayes |
| Mayes, with Harris | #26 | C4 Accounts (Harris's first version merged in, `baffd2f`) |
| Mayes | #27 | C3 Area page at `/areas/<id>` |
| Harris | #28 | C5 Forecast panel from weather.gov, cached in `weather_forecasts` |
| Harris | #29 | C7 Saved areas with notes at `/my-areas` |
| Harris | #30 | C6 River panel and 7-day flow chart from USGS |
| Harris | #31 | N2 Trip log, full CRUD on the new `trips` table |
| Mayes | #32 | C1 Areas tagged through the `area_activities` table |
| Mayes | #34 | Remove the kit's examples blueprint, page and table (#13) |
| Mayes | #35 | C2 City, radius and activity search meets its Done when |
| Mayes | #37 | Add `tzdata` so the app starts on Windows (#36) |
| Mayes | #40 | C4 Home city and delete account on `/account`, full CRUD on `users` |
| Harris | #41 | N8 My pins, full CRUD on the new `pins` table |
| Mayes | #43 | README: bring the pull request and features tables up to date (#42) |
| Mayes | #45 | Scope change: C1's count check is against tagged areas (#44) |
| Mayes | #47 | Seed data: a public demo member with saved areas, trips and pins (#46) |
| Mayes | #48 | N4 Map filters: Managed by (agency) and Minimum size (acres) |
| Mayes | #49 | N3 Mini-map on the area page: the boundary and the nearest gauge |
| Harris | #51 | N1 Good to go badge on My areas: weather.gov and USGS combined (#14) |
| Mayes | #54 | Fix the N3 mini-map drawing no outline or gauge |
| Mayes | #56 | README: the problem walkthrough with screenshots, and plan against build |
| Harris | #57 | N1 badge stops calling the APIs after 10 s; flow chart's x-axis titled (#52) |
| Mayes | #59 | README: the success test, answered (#58) |
| Harris | #61 | C5 The area page's forecast always includes the coming weekend (#60) |
| Mayes | #62 | README: the forecast screenshot retaken with the weekend |
| Mayes | #63 | README: the project video linked at the top |

## Project documents

| | What it is for |
|---|---|
| [`prd.md`](prd.md) | The problem, who has it, the scope and every Core feature's **Done when**. Locked after Phase 1 |
| [`database/schema.md`](database/schema.md) | The database design and why, with a change log |
| [`database/diagram/`](database/diagram/) | The schema diagram |
| [`CLAUDE.md`](CLAUDE.md) | How Claude Code works on this project |
| [`docs/doe-framework.md`](docs/doe-framework.md) | How the skills in `.claude/skills/` are built: Directive, Orchestration, Execution |
| [Milestones](../../milestones) | **Core** (must ship) and **Nice-to-have** |
| [Issues](../../issues) | The work, one issue per piece |
| [Pull requests](../../pulls?q=is%3Apr) | How each piece reached `main`, and who reviewed it |

## Features

From [`prd.md`](prd.md) section 6. **Built** means it works on the live site
today; everything else is planned for Modules 7–8 and tracked in the
[Core](../../milestone/1) and Nice-to-have milestones.

| # | Feature | Owner | Status |
|---|---|---|---|
| C1 | Statewide public-lands data, tagged hunting / fishing / hiking through `area_activities` | Mayes | Done, checked on the live site (391 areas, tags read from `area_activities`) (#32) |
| C2 | Search by city, 10–100-mile radius and activity, on a phone too | Mayes | Done, checked on the live site (#35) |
| C3 | Area page at `/areas/<id>`: description, activities, acres, agency, directions, website | Mayes | Done, checked on the live site (#27) |
| C4 | Accounts: register, log in, log out; members-only `/account` page, where a member changes their home city or deletes their account (full CRUD on `users`) | Mayes (from Harris, 2026-11-30) | Done, checked on the live site: register, log in, log out (#26); home city and delete account (#40) |
| C5 | Forecast for the area from weather.gov, cached for an hour: the next six periods, plus the coming weekend on any day | Harris | Done, checked on the live site (#28; weekend added in #60) |
| C6 | Nearest USGS river gauge and a 7-day flow chart | Harris | Done, checked on the live site (#30) |
| C7 | Saved areas with notes at `/my-areas` | Harris | Done, checked on the live site (#29) |
| N1 | **Good to go** or **Check conditions** badge on each saved area on My areas, combining the weekend rain chance (weather.gov, under 40%) and the nearest gauge's flow against its 7-day median (USGS), with the reason. An area with no gauge is judged on the forecast alone, and says so. This is where the two APIs work together | Harris | Done, checked on the live site (#14) |
| N5–N7 | Season dates, shared lists, sunrise/sunset | — | Nice-to-have |
| N3 | A mini-map on the area page with the area's outline and its nearest river gauge, labelled | Mayes | Done, checked on the live site (#16) |
| N4 | Filter the map by who manages the land (**Managed by**: Georgia DNR, Federal, City or county) and a **Minimum size** in acres | Mayes | Done, checked on the live site (#17) |
| N2 | Trip log: date, activity and notes per trip, on the area page (`trips` table) | Harris | Done, checked on the live site (#31). Full CRUD on `trips` |
| N8 | Personal pins: drop a pin anywhere on a map with your own description, on **My pins** (`/my-pins`) (added 2026-11-30, #24) | Harris (from Mayes, 2026-12-03) | Done, checked on the live site (#41). Full CRUD on `pins` |

## Problem walkthrough

**The problem.** It is Friday night in Milledgeville, and Mayes wants to fish
somewhere close on Saturday morning. Before Georgia Outdoors that meant four or
five sites that don't know about each other: the DNR's WMA pages and its
regulations PDF to find public water, Google Maps to see how far each one is, a
weather app for the nearest town (not the lake), and the USGS Water Dashboard to
see whether the river is up. The river check is the one that gets skipped, and
the one that ruins a fishing trip. (`prd.md` sections 1–3.)

**What Mayes does now, on a phone.** Screenshots are from the live site,
taken on Monday 7 December 2026, at phone size.

**1. Open the site.** The map opens on all of Georgia's public land that is open
for hunting, fishing or hiking: 391 areas, clustered.

<img src="docs/screenshots/01-map-phone.jpg" alt="The map on a phone, with clusters of areas across Georgia and the menu button at the top left" width="300">

**2. Narrow it to what Mayes wants.** The menu opens the filters: **Near a city**
→ Milledgeville, **Distance** → 25 mi, and **Activities** → Fishing only. Two
areas are left, nearest first: Lake Sinclair Boat Ramp (8.8 mi) and Cedar Creek
WMA. (**Managed by** and **Minimum size** can narrow it further.)

<img src="docs/screenshots/02-search-filters.jpg" alt="The filters: Milledgeville, 25 miles, Fishing only, and the two areas that match" width="300">

**3. Pick Lake Sinclair Boat Ramp.** The map flies to it and shows what it is,
who manages it and how big it is, with **Area page**, **Directions** and the
agency's own website.

<img src="docs/screenshots/04-area-on-map.jpg" alt="Lake Sinclair Boat Ramp's popup on the map: description, type, acreage, agency, county and buttons" width="300">

**4. Open its area page.** Everything about this one place is on one page that
can be texted to a friend: what it is, the activities, directions, and a
mini-map of its outline with the nearest river gauge marked.

<img src="docs/screenshots/05-area-page.jpg" alt="The area page for Lake Sinclair Boat Ramp: name, Fishing, description, details, Directions, and the mini-map" width="300">
<img src="docs/screenshots/05b-mini-map.jpg" alt="The mini-map: the boat ramp's small outline on Lake Sinclair and the gauge on the Oconee at Milledgeville, labelled" width="300">

**5. Check the forecast, for the ramp, not the town.** The weather.gov forecast
for the area's own centre point: the next six periods, then the coming weekend,
whatever day it is (#61). Rain moves in on Wednesday, but Saturday is sunny and
dry: a good morning to fish.

<img src="docs/screenshots/06-forecast.jpg" alt="Forecast panel: the next six periods, then Saturday, Saturday Night, Sunday and Sunday Night, each with temperature, rain chance and conditions, from the National Weather Service" width="300">

**6. Check the river: the step that used to get skipped.** The nearest USGS gauge
(Oconee River at Milledgeville, 8.8 mi away) is right under the forecast, with
the latest flow, the gage height and a 7-day flow chart. This week the flow
jumped after Sunday night's rain, from 335 to 521 ft³/s: rising.

<img src="docs/screenshots/07-river.jpg" alt="River panel: Oconee River at Milledgeville, flow 521 cubic feet per second, gage height 7.41 feet, and a 7-day chart rising on Sunday" width="300">

**7. Save it, with a note.** Signed in, Mayes saves the area to **My areas** with
a note for next time.

<img src="docs/screenshots/08-save-with-note.jpg" alt="The Save form with the note: Bass are on the points early. Check the Oconee flow before going." width="300">

**8. Friday night next week: check the whole list at once.** **My areas** puts a
**Good to go** or **Check conditions** badge on every saved area, combining the
weekend's rain chance (weather.gov) with whether the river is below its 7-day
median (USGS). Today both say **Check conditions**: a 60% chance of rain this
weekend, and both rivers at or above their median after Sunday's rain. So
Mayes waits for the water to drop, without having opened another site.

<img src="docs/screenshots/09-my-areas.jpg" alt="My areas: Lake Sinclair Boat Ramp and Cedar Creek WMA, each with a Check conditions badge, the reason, and the note" width="300">

## The success test, answered

**The test** (`prd.md` section 4): *on a phone, one of us picks a fishing area
within 25 miles of Milledgeville and sees its weekend forecast and nearest river
flow in under two minutes, without opening any other website.*

**How we ran it:** from the home page of the live site, with a stopwatch:
filters → Milledgeville, 25 mi, Fishing only → an area → its area page → scroll
to Forecast and River. No other site or app.

| Who | Phone | Date | Area | Time | Other sites |
|---|---|---|---|---|---|
| Mayes | iPhone, Safari | Mon 7 Dec 2026 | Lake Sinclair Boat Ramp | **32.39 s** | None |
| Mayes (rerun, with #61) | iPhone, Safari | Mon 7 Dec 2026 | Lake Sinclair Boat Ramp | **29.50 s** | None |
| Harris (with #61) | iPhone, Safari | Mon 7 Dec 2026 | Lake Sinclair Boat Ramp | **31.48 s** | None |

**First run: partly met.** The time was well under two minutes, with no other
site, and the river flow was there. **But the weekend's forecast was not.** On
a Monday the area page's forecast showed the next six periods (about three
days), so it reached Wednesday, not Saturday. The weekend was in the app, in the
**Good to go** badge on **My areas** (step 8 above), but that needs an account
and a saved area, so it is not the path the test describes.

**The fix, and the rerun: met.** Harris's #61 makes the area page's forecast
always include the coming Saturday and Sunday, whatever the day. With #61
deployed to the live site for testing, we each ran the test again: both under
32 seconds, with the weekend's forecast and the river flow on the area page and
no other site.

## Plan against build

`prd.md` is the Phase 1 contract and is unedited; every change since is a dated
row in its **Scope changes** table and an issue. What was built differently from
the plan, and why:

| What changed | Why | Where |
|---|---|---|
| C4 Accounts moved from Harris to Mayes, and gained change home city and delete account | Mayes's map and saved areas both needed accounts first; full CRUD on `users` | prd.md Scope changes 2026-11-30 and 2026-12-03, #39 |
| C6 finds gauges with USGS `time-series-metadata` and reads `continuous?time=P7D`, not `monitoring-locations` and `latest-continuous` as section 8 says | Most stations near an area don't measure flow; this finds the ones that do, and gets the 7 days the chart needs in one call | prd.md Scope changes 2026-12-02, #30 |
| C1's count is checked against areas with at least one activity (391), not every row in `areas` (2035) | The pipeline keeps every public area; the map shows the ones with hunting, fishing or hiking | prd.md Scope changes 2026-12-03, #44 |
| N8 Personal pins added, then moved from Mayes to Harris | Pins were part of the problem (Google Maps pins with no notes); Harris built them as the third CRUD table | prd.md Scope changes 2026-11-30 and 2026-12-03, #24 |
| C5's forecast panel shows the coming weekend on any day, not only the next six periods | Our first success test, on a Monday, showed the forecast only to Wednesday, so the test's "weekend forecast" wasn't on the area page. Harris fixed it and we reran the test: met | #60, #61, and "The success test, answered" above |
| Nice-to-have built: N1, N2, N3, N4, N8. Not built: N5 season dates, N6 shared lists, N7 sunrise/sunset | Core first, then the Nice-to-haves that answer "should I go this weekend?" (N1, N3) and the CRUD tables | Nice-to-have milestone |
| Known gaps, still open | A closer gauge can be missed when another area's is cached (#33); one shared nearest-gauge query (#50) | Issues |

## Configuration

Every environment variable the app reads. **Names, never values.** Someone
should be able to deploy this project from this README alone. Neither external
API (weather.gov, USGS Water Data) needs a key, so there is no API variable.

| Variable | What it is for | Where to get it |
|---|---|---|
| `DATABASE_URL` | The MySQL connection string. On the server, the class database. Locally, optionally a MySQL server on your own computer (the data pipeline needs one) | On the server: the team's one database, `martin_marchetti_project` (created under Mayes's account, shared with Harris), set on `martin-marchetti-project` from `mysql:url` with the output hidden (Module 5). Locally: leave it empty, or point it at your own MySQL for the pipeline |
| `FLASK_SECRET_KEY` | Signs session cookies, so logins survive a restart | Generate one; never reuse it between apps |

## Tech stack

- Python 3.12 / Flask
- MySQL 8 with spatial columns (`mysql-connector-python`)
- Bootstrap 5
- Leaflet 1.9 and Leaflet.markercluster, with OpenStreetMap tiles
- Data pipeline: geopandas, shapely, pyproj, SQLAlchemy (run on your own computer, never on the server)
- Deployed with Dokku on iscs2.gcsu.edu
- weather.gov (National Weather Service API) — forecasts, no key
- USGS Water Data API (`api.waterdata.usgs.gov`) — river gauges and flow, no key
- Chart.js (from a CDN) — the 7-day river flow chart

---

# Working on it

How to run this app, where things live, and what to do when it breaks.

## Getting it running

Once per project, make a virtual environment and install the packages:

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate
# Windows
venv\Scripts\activate

pip install -r requirements.txt
```

Then, every time you work on it:

```bash
source venv/bin/activate    # Windows: venv\Scripts\activate
python app.py
```

Open <http://127.0.0.1:5000>. The map, About, and the error pages all load.
The map's data comes from the database, so with `DATABASE_URL` empty the map
shows Georgia but no areas or cities, and says the database isn't set up.

If your prompt does not start with `(venv)`, the activate line did not run, and
`python app.py` will fail with `ModuleNotFoundError: No module named 'flask'`.

## What each file is

| File | What it does |
|---|---|
| `app.py` | The app itself: the Map and About pages, `/healthz`, error pages, and blueprint registration |
| `blueprints/areas.py` | The map's data: the `/api/cities`, `/api/areas`, `/api/areas/<id>` and `/api/areas/geojson` routes (Mayes) |
| `templates/base.html` | The navbar and footer every page shares |
| `templates/index.html` | The map page: sidebar filters plus the map. Its JavaScript calls the routes in `blueprints/areas.py` |
| `templates/about.html` | About the site and its data sources |
| `static/js/` | `app.js` (state, API calls, sidebar), `map.js` (Leaflet: markers, boundaries, popups), `filters.js` (city search) |
| `static/css/style.css` | The site's styles |
| `static/data/georgia-boundary.geojson` | A simplified state outline drawn on the map |
| `pipeline/` | Loads the real public-lands data into MySQL. See "Loading the map data" below |
| `requirements.txt` | The packages the web app needs (the pipeline's are in `pipeline/requirements.txt`) |
| `Procfile`, `gunicorn.conf.py`, `runtime.txt` | How the class server runs the app. Leave these alone |
| `database/schema.sql`, `seed_data.sql` | The tables (see `schema.md`), and the starting rows: cities, activities, and the public demo member with saved areas, trips and pins |
| `database/schema.md`, `database/diagram/` | Why the schema is the shape it is, with a change log, and its diagram |
| `CLAUDE.md`, `prd.md`, `.github/`, `.claude/`, `docs/` | The course's process files |
| `docs/screenshots/` | The finished app at phone size, used by the problem walkthrough above (taken from the live site on 2026-12-07) |
| `.env.example` | Every variable the app reads, by name, with no values |

A route and a template are two halves of one page. `app.py` decides *what* the
page says; the template in `templates/` decides *how it looks*. On the map page
there is a third piece: the JavaScript in `static/js/`, which fetches the data
from `blueprints/areas.py` after the page loads.

## Setting up the database

Load `database/schema.sql` first, then `database/seed_data.sql`. That creates
the tables and fills in 28 Georgia cities. The `areas` table is filled by the
pipeline. The demo member's saved areas, trips and pins point at areas, so load
`seed_data.sql` again after the pipeline (it is safe to run more than once). The database must be **MySQL 8.0.19 or newer**.

On your own computer (MySQL Workbench, or the command line):

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS georgia_outdoors"
mysql -u root -p georgia_outdoors < database/schema.sql
mysql -u root -p georgia_outdoors < database/seed_data.sql
```

Then put `DATABASE_URL=mysql://root:yourpassword@127.0.0.1:3306/georgia_outdoors`
in your `.env` (percent-encode `@ / # +` in the password).

## Loading the map data

The pipeline runs on **your own computer**, against your local MySQL. It needs
packages the server doesn't, so install them separately:

```bash
pip install -r pipeline/requirements.txt
```

### 1. Download the source data into `raw_data/`

```
raw_data/
  padus/                  PAD-US Georgia: a .gdb folder or a .shp file
  ga_dnr_lands.geojson    written by pipeline/download_dnr.py
  counties/               Census county boundaries (.shp, .geojson, or .gpkg)
  ga_wmas.csv             optional: name, acres, phone, map_url
  water/                  optional: USGS NHD Georgia state geodatabase (.gdb)
```

| File | Where to get it |
|---|---|
| **PAD-US** | https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-download. Download the Georgia state file. The "Fee" layer is used, keeping only Open or Restricted Access land |
| **GA DNR lands** | The GADNRLands2015 layer URL is already in `DNR_REST_URL` in `pipeline/config.py`. Run `python pipeline/download_dnr.py` |
| **Counties** | https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html. Download "Counties" (500k) |
| **WMA CSV** (optional) | A CSV with columns `name, acres, phone, map_url`, matched to areas by name |
| **Water** (optional) | https://www.usgs.gov/national-hydrography/access-national-hydrography-products. The Georgia state geodatabase enables the "touches a lake or river" fishing rule |

`raw_data/` is in `.gitignore`. The files are large and never go to GitHub.

> **Field names change between data versions.** They're all in
> `pipeline/config.py` as lists of candidate names. The DNR names in particular
> are guesses; check them against the layer's REST page. If a name isn't found,
> the pipeline stops and lists the columns the file actually has.

### 2. Run the pipeline

```bash
python pipeline/build_db.py
```

1. **import.py**: reads each source, reprojects it to WGS84, fixes invalid geometry, simplifies boundaries, and computes the center point, acreage, and counties.
2. **dedupe.py**: merges PAD-US and DNR records for the same place (names match, or 80%+ overlap), and merges in the WMA CSV.
3. **classify.py**: tags hunting, fishing, and hiking by the rules in `config.py`, recording which rule did it. Every tag is marked "likely".
4. **describe.py**: writes a 2–3 sentence description from database fields only, including the nearest city's distance and direction.

It ends with a summary: inserted, updated, skipped, errors. Re-running is safe;
rows are matched on `source_key`, so they're updated, not duplicated.

### 3. Copy the data to your live app

Your laptop can't reach the class database, so export the two tables from your
local MySQL and import them on the server:

```bash
mysqldump -u root -p georgia_outdoors areas cities > georgia_outdoors_data.sql
ssh dokku@iscs2.gcsu.edu mysql:import <your-database-name> < georgia_outdoors_data.sql
```

Load `database/schema.sql` on the server first if you haven't already.

## Editing a description by hand

Set `description_source = 'manual'` so the pipeline never overwrites your text:

```sql
UPDATE areas
SET description = 'Pinelog WMA covers rolling hills in Bartow and Cherokee counties. Check DNR''s website for current seasons and regulations.',
    description_source = 'manual'
WHERE name = 'Pinelog WMA';
```

(Inside SQL strings, an apostrophe is written as two: `''`.) To go back to the
generated text, set `description_source = 'template'` and run
`python pipeline/describe.py`.

## A note on coordinates

MySQL stores SRID 4326 points **latitude first**; GeoJSON and Leaflet use
**longitude first**. So this project never hand-writes WKT for spatial columns:
data goes in with `ST_GeomFromGeoJSON` (or `'axis-order=long-lat'`) and comes
out with `ST_AsGeoJSON`, `ST_Latitude`, and `ST_Longitude`.

## Deploying

Two remotes, two different jobs. You need **both**.

| Remote | What it is for |
|---|---|
| `origin` | GitHub. Your code and its history. This is what gets graded |
| `dokku` | The class server. This is what makes the site live |

**The team has one app**, `martin-marchetti-project`, already created by
Mayes. Do not create a second one. Each partner adds the same remote once:

```bash
git remote add dokku dokku@iscs2.gcsu.edu:martin-marchetti-project
```

Then, every time you want the live site to catch up with your edits:

```bash
git add .
git commit -m "Add the routes"
git push origin main    # your code, to GitHub
git push dokku main     # your site, to the class server
```

Pushing to `origin` does **not** update your live site, and pushing to `dokku`
does not save your work to GitHub. Do both, every time.

Visit `/healthz` on your live site to prove the app is actually up. You can own
ten apps and run four at a time; `ssh dokku@iscs2.gcsu.edu ps:stop <app>` frees
a running slot without destroying anything.

## Using the database

```python
from database import get_connection

conn = get_connection()
try:
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM areas WHERE id = %s", (area_id,))
    row = cursor.fetchone()
finally:
    conn.close()
```

Always use `%s` placeholders and pass the values separately. Building a query
by joining strings together is how SQL injection gets in, and it will cost you
marks.

| Variable | What it does | If you leave it unset |
|---|---|---|
| `DATABASE_URL` | Your database connection string | The app runs; pages needing a database explain that there is not one yet |
| `FLASK_SECRET_KEY` | Signs session cookies | The app runs; anyone logged in is logged out on every restart |

Locally these go in `.env`. On the class server:

```bash
ssh dokku@iscs2.gcsu.edu config:set your-app-name DATABASE_URL=mysql://user:password@host:3306/dbname
```

## If something goes wrong

| What you see | What it means |
|---|---|
| `ModuleNotFoundError: No module named 'flask'` | The venv is not activated. Look for `(venv)` in your prompt |
| `ModuleNotFoundError: No module named 'geopandas'` | Pipeline packages not installed: `pip install -r pipeline/requirements.txt` |
| `Address already in use` | An older `python app.py` is still running. `Ctrl-C` it, or close that terminal |
| `jinja2.exceptions.TemplateNotFound` | The filename in `render_template(...)` does not match the file in `templates/` |
| The map shows "Couldn't load areas" | No database, or the tables aren't loaded. Check `/healthz`, then load `schema.sql` and `seed_data.sql` |
| The map loads but has no areas | The pipeline hasn't been run against this database (or its data wasn't imported on the server) |
| `Permission denied (publickey)` | Your SSH key is not registered yet. See Module 1 Lesson 4 |
| `repository ... does not exist` | You skipped `apps:create`, or the app name has dots instead of dashes |
| `Everything up-to-date` but the site is unchanged | You committed nothing. Run `git add .` and `git commit` first |
| Deploy succeeds, site does not respond | `Procfile` misspelled — capital P, no file extension |
| `Access denied` from MySQL | Wrong password, or it contains `@ / # +` and was not percent-encoded (`@` becomes `%40`) |
| "No database yet" page | `DATABASE_URL` is not set on that app. `ssh dokku@iscs2.gcsu.edu config:keys your-app-name` |
| Anything else | `ssh dokku@iscs2.gcsu.edu logs your-app-name` |

## What not to change

`Procfile`, `gunicorn.conf.py` and `runtime.txt` are tuned for the class
server's memory limit and pin the Python version, so a build that works today
still works in November. Changing them is how a deploy stops working for
reasons that are hard to find.

Never commit a `.env` file, and never put a password in a file that git tracks.
`.gitignore` already blocks `.env` — leave that line in place.

## Disclaimer

Boundaries and activities are approximate. Always check the managing agency's
regulations before you go.
