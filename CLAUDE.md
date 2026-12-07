# Working in this project

This is the CBIS 4210 / CBIS 5210 final project at Georgia College — one
Flask app, built by **two partners** across Modules 6, 7 and 8, deployed to a
Dokku server called iscs2. Read this before writing or changing anything here.

**The person you are helping is learning this, and is graded on understanding
it — not on the code existing.** Each partner explains their own component out
loud in an in-class code walkthrough. So when you change something, say in one
or two plain sentences what you changed and why it works. Do not refactor
beyond what was asked, do not introduce a pattern the project is not already
using, and do not do in three files what the project does in one. A student
cannot walk through code they have never seen the shape of.

**The grade is 60% process and 40% outcome.** The PRD, the backlog and its
milestones, the pull requests, this file and `README.md` — and whether the plan
and the work still agree — are most of the mark. Never skip the process to get
to the code faster.

## This project (from prd.md)

The team fills this section in from `prd.md` in Phase 1, and keeps it true. If
it still says _TODO_, ask what the project is rather than guessing, and point
them at `prd.md`. When `prd.md` and this section disagree, ask which one is
right — do not silently pick one.

**Georgia Outdoors** — a map of Georgia's public hunting, fishing and hiking
land, with each area's forecast and nearest river gauge on one page.

- **The problem, and who has it:** The partners themselves (Mayes Marchetti and
  Harris Whiddon) plan weekend hunting, fishing and hiking trips on public land
  near Milledgeville. Deciding where to go takes four or five sites — DNR WMA
  pages and PDFs, Google Maps, a weather app for the nearest town, the USGS
  Water Dashboard — and none of them knows about the others. Success test: on a
  phone, pick a fishing area within 25 miles of Milledgeville and see its
  weekend forecast and nearest river flow in under two minutes, without opening
  another site.
- **Partners and what each owns:**
  - **Mayes Marchetti** (@MayesMarchetti): `blueprints/areas.py` (map API
    routes and the `/areas/<id>` page), `templates/index.html`,
    `templates/area.html`, `static/js/`, `pipeline/`, `blueprints/auth.py`,
    `templates/auth/`; tables `areas`, `cities`, `activities`,
    `area_activities`, `users`. Core C1–C4 (C4 taken over from Harris, with
    their agreement, on 2026-11-30 — see prd.md Scope changes) and
    Nice-to-have N3 (mini-map on the area page, #16) and N4 (map filters
    by agency and minimum size, #17). N3's `area_gauge_point()` in
    `areas.py` only reads Harris's `river_gauges` and uses Harris's
    `GAUGE_RADIUS_MILES`; it is called from `area.html`'s scripts block so
    it runs after `_conditions.html`.
  - **Harris Whiddon** (@whiddonharris-svg): `blueprints/saved.py`,
    `blueprints/conditions.py`, `blueprints/trips.py`, `blueprints/pins.py`,
    `templates/my_areas.html`, `templates/_conditions.html`,
    `templates/trip_edit.html`, `templates/my_pins.html`; tables `saved_areas`,
    `trips`, `pins`, `weather_forecasts`, `river_gauges`, `river_readings`; the
    weather.gov and USGS integrations. Core C5–C7, Nice-to-have N1, N2 and N8 (N8
    taken over from Mayes on 2026-12-03 — see prd.md Scope changes).
  - **Shared** (reviewed PR only): `app.py`, `templates/base.html`,
    `database/schema.sql`, `database/schema.md`, `prd.md`, this file,
    `README.md`.
- **Core features:**
  - C1 Statewide public-lands data on the live site, tagged through `area_activities` (Mayes)
  - C2 Search by city, radius and activity on the map (Mayes)
  - C3 Area page at `/areas/<id>` (Mayes)
  - C4 Accounts: register, log in, log out; on `/account`, change home city and delete the account, so `users` has full CRUD (Mayes; was Harris until 2026-11-30)
  - C5 Forecast panel on the area page, from weather.gov: the next six periods plus the coming weekend, on any day (#61) (Harris)
  - C6 River panel and 7-day flow chart on the area page, from USGS (Harris)
  - C7 Saved areas with notes at `/my-areas` (Harris)
- **Tables** (detail and ON DELETE reasons in `database/schema.md`):
  - `areas` — one public area, with `boundary` and `centroid` (SRID 4326). Filled by `pipeline/`, matched on `source_key`. Holds every public area (2035), but the map lists only the ones with a row in `area_activities` (391); C1's count check is against those (prd.md Scope changes, 2026-12-03, #44)
  - `cities` — search starting points; `users.home_city_id` → here (SET NULL)
  - `activities` — hunting, fishing, hiking (seeded in `seed_data.sql`)
  - `seed_data.sql` also adds a **public demo member** (`demo@georgia-outdoors.example`, password in README, stored hashed) with saved areas, trips and pins, so the private member pages look in use (#46). That login is deliberate and is not a leaked secret
  - `area_activities` — junction areas ↔ activities, with `rule` and `confidence` (CASCADE from areas, RESTRICT from activities). The only record of an area's activities: C1 moved the map and pipeline onto it and dropped the old `areas.activities` JSON column
  - `users` — email (UNIQUE), `password_hash`, `home_city_id`
  - `saved_areas` — junction users ↔ areas with a `note`; PK (user_id, area_id) (CASCADE from both)
  - `pins` — a member's private map pins (N8): `location` POINT SRID 4326 (SPATIAL index), `description` (CASCADE from users)
  - `trips` — a member's trip log (N2): `trip_date`, one `activity_id`, a `note`; its own `id`, since one member logs many trips to one area (CASCADE from users and areas, RESTRICT from activities)
  - `weather_forecasts` — weather.gov cache, one row per area (CASCADE from areas)
  - `river_gauges` — USGS gauge cache with a spatial `location`; **no FK to areas** — the nearest gauge is found with `ST_Distance_Sphere`
  - `river_readings` — USGS hourly readings, UNIQUE (gauge_id, reading_time) (CASCADE from river_gauges)
- **External APIs:** neither needs a key, so there is no API environment
  variable — the app reads only `DATABASE_URL` and `FLASK_SECRET_KEY`.
  - **weather.gov** — `/points/{lat},{lon}` then `/gridpoints/{office}/{x},{y}/forecast`. Must send a `User-Agent` header. Cached in `weather_forecasts` for 1 hour.
  - **USGS Water Data** (`api.waterdata.usgs.gov/ogcapi/v0`) — `time-series-metadata` (bbox, `parameter_code=00060`) to find gauges that really measure flow, `monitoring-locations` (by id) for their names, `continuous?time=P7D` for 7 days of readings. Flow is parameter `00060`, gage height `00065`. (This differs from prd.md section 8, which names `monitoring-locations` (bbox) and `latest-continuous`; the reasons are the 2026-12-02 row in prd.md's Scope changes table. Known gap: a closer gauge can be missed when another area's gauge is already cached, #33.) Cached in `river_gauges` / `river_readings` for 1 hour. Not the old `waterservices.usgs.gov`, which USGS is retiring.
  - Check them with the `check-apis` skill.
- **Rules for this project:**
  - Every route that changes data (save, edit a note, remove, log out) requires a signed-in user, is a `POST`, and filters by the signed-in `user_id` in its SQL.
  - Every external API call has a 5-second timeout, reads the cache table first, and on failure renders the page anyway with a sentence in that panel ("Forecast unavailable right now"). An API is never allowed to make a page 500.
  - Spatial SQL follows the axis-order rules at the top of `schema.sql`: in with `ST_GeomFromGeoJSON` or `'axis-order=long-lat'`, out with `ST_AsGeoJSON`, `ST_Latitude`, `ST_Longitude`. Never hand-written WKT, never `ST_X`/`ST_Y`.
  - The area page is Mayes's template; Harris's panels go into it through `{% include "_conditions.html" %}`, so neither partner edits the other's file to add a panel.
  - The pipeline runs on a laptop only. Never import geopandas/shapely from the web app or add them to the top-level `requirements.txt`.
  - Passwords use `werkzeug.security` (`generate_password_hash` / `check_password_hash`), which comes with Flask — no new package.
- **Do not:**
  - Do not read `.env`, print a secret, or run `config:show` — see "Secrets" below.
  - Do not edit `prd.md` sections 1–9; scope changes are a dated row in its Scope changes table plus an issue.
  - Do not add a table or column without asking, and never change `schema.sql` without `schema.md`'s change log and the diagram in the same commit.
  - Do not edit the other partner's files (section 7 of `prd.md`); suggest an issue for them instead.
  - Do not call weather.gov or USGS from the map's list or GeoJSON routes — only from the area page, one area at a time, and from My areas' N1 badge, which reuses the area page's `area_forecast` / `area_river` (cache first, 5-second timeout) for each of the member's own saved areas.
  - Do not create a second Dokku project app. The team has one: `martin-marchetti-project`.

The course pages — each phase's brief, its rubric and the lessons — are on the
course site, not in this repository: <https://iscs1.gcsu.edu/4210> or
<https://iscs1.gcsu.edu/5210>. When a question is "what does the rubric want",
ask the student to check there rather than guessing.

## Which documents are locked, and which are alive

| Document | Policy |
|---|---|
| `prd.md` | **Locked once Phase 1 passes.** Never edit sections 1–9 to match what was built. A scope change is a dated row in its **Scope changes** table at the bottom, plus the issue that carries it. |
| `database/schema.sql`, `database/schema.md`, `database/diagram/` | **Adjustable.** Change them together, in one commit, with a line in schema.md's change log saying why. |
| `CLAUDE.md`, `README.md` | **Alive.** Keep them true as the project changes. A stale CLAUDE.md is worse than none, because you trust it. |
| Issues and milestones | **The most alive of all.** Scope changes, discoveries and cuts are tracked here. |

If asked to "update the PRD" after Phase 1, say that it is locked and offer the
Scope changes row and an issue instead.

## Two partners, one repository

- Each partner **owns a named component** (PRD section 7). Work inside the
  component of the person you are helping. If a change needs the partner's
  files, say so and suggest an issue for them, rather than editing their code.
- **Shared files** — `app.py`, `templates/base.html`, `database/schema.sql` —
  change only through a pull request the partner reviews.
- **The team has one Dokku app**, `martin-marchetti-project`
  (<https://iscs2.gcsu.edu:7247/>), created by Mayes. Dr. Marshall gives Harris
  access to it once Phase 1 is turned in; from then on both partners push to
  the same app. Never create a second project app.

## The loop

**The student directs; you run the commands.** They are taught the ideas
behind issues, branches, pull requests and worktrees, not the commands, and
they check your work on github.com. So when you run a `git` or `gh` command,
say in one plain sentence what it did and why — that is how they learn to read
it. If `gh` is not signed in, ask them to run `! gh auth login` themselves; it
needs their browser.

Every piece of work goes the same way, the same seven steps every time:

1. **Pull `main`** (`git checkout main`, `git pull`) and say what the partner
   changed.
2. **Pick an issue** from the Core milestone (`gh issue list --milestone
   Core`) and read it, including its **Done when**. If the requested change has
   no issue, suggest creating one (`gh issue create`) in the right milestone
   before writing code.
3. **Branch** from current `main`, for that one issue: `git checkout -b
   feature-<short-name>` — or a worktree (`git worktree add -b
   feature-<short-name> ../<repo>-<short-name>`) when two sessions are open at
   once. Never commit feature work straight to `main`.
4. **Build it**, one step at a time, letting the student check each step.
5. **Test it against the Done when — on the live site**, not just locally.
   Deploying a branch for testing: `git push dokku <branch>:main`.
6. **Open a pull request**: `git push -u origin <branch>`, then `gh pr create`
   — fill in every section of the template, with `Closes #<n>`. **The partner
   reviews and merges it.** Never a local merge into `main`, and never merge
   your own student's pull request for them.
7. **Pull `main` again**, `git push dokku main`, delete the branch (and
   `git worktree remove` the folder if there was one), and check the backlog
   still tells the truth.

When a feature is added, changed or dropped, update this file's "This project"
section and `README.md` in the same pull request.

## Skills: the DOE framework

This project follows **Directive / Orchestration / Execution**
([`docs/doe-framework.md`](docs/doe-framework.md)). This file and each
`SKILL.md` are directives; you orchestrate; scripts under
`.claude/skills/*/scripts/` execute. You decide which script to run and explain
what it printed. You do not redo by hand what a script already does.

- **`check-apis`** — calls every API in `.claude/skills/check-apis/apis.json`
  and prints JSON. Use it whenever an API's behaviour is in question, and for
  the trimmed response that `prd.md` section 8 asks for. Keep `apis.json` in
  step with `prd.md` section 8 and `.env.example`.
- When the student wants a repeated, step-by-step job made dependable, suggest
  a skill in this shape — directive, data file, script — following the habits
  in the doc: dry run unless `--confirm`, fail loudly on anything missing, rules
  in data, output as JSON or a table.
- **Never a skill for the git, GitHub or Dokku steps.** The student is learning
  those by repetition, one command at a time, as in "The loop" above. A script
  that bundled them would hide what they are meant to see.

## What this is

A Flask application: a Python program that runs on a server, decides what each
page says, and hands the browser finished HTML. It starts from the same Flask
kit the team used in Modules 3–5, so the layout below is familiar.

It boots with no configuration. `DATABASE_URL` is set only on each partner's
Dokku app, never in the local `.env` — a laptop cannot reach the class
database. So locally the database pages say "No database yet" rather than
crashing. That is correct; do not "fix" it by adding a check in a route, and
test database features on the live app.

## Running it

Once per project:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Then every time:

```bash
source venv/bin/activate        # Windows: venv\Scripts\activate
python app.py
```

It serves <http://127.0.0.1:5000>. Leave it running while editing — Flask
reloads itself when a `.py` file is saved; a template or CSS change just needs
a browser refresh. `Ctrl-C` stops it.

If the prompt does not start with `(venv)` the activate line did not run, and
`python app.py` fails with `ModuleNotFoundError: No module named 'flask'`.
That is the single most common problem in this project. Check it first.

## What each file is

| File | What it does |
|---|---|
| `app.py` | The app: one function per page, each with an `@app.route` above it. Blueprints are registered here |
| `templates/base.html` | The navbar and footer every page shares. The student's name goes here, and one Bootstrap `bg-*` class sets the navbar colour |
| `templates/index.html`, `about.html` | The content pages. They `extend` base.html rather than repeating it |
| `static/css/style.css` | The student's styles. Almost empty on purpose |
| `requirements.txt` | The packages this app needs |
| `Procfile`, `gunicorn.conf.py`, `runtime.txt` | How the class server runs the app. **Do not change these** |
| `.env.example` | Every environment variable the app reads, by name, with no values |
| `blueprints/` | One file per group of pages: `areas.py`, `auth.py`, `conditions.py`, `saved.py`, `trips.py`, `pins.py`. The kit's `examples.py` was removed (#13) |
| `prd.md` | The problem, who has it, the Core and Nice-to-have scope with each feature's **Done when**, the APIs, and who owns what. **Locked after Phase 1** |
| `database/schema.sql`, `database/seed_data.sql` | The tables and the starting rows |
| `database/schema.md` | Why the schema is the shape it is, and a change log. Changes with `schema.sql` |
| `database/diagram/` | The schema diagram image |
| `.github/ISSUE_TEMPLATE/` | The shapes `gh issue create` offers: feature, bug, task |
| `.github/pull_request_template.md` | What every pull request description must say |
| `.github/workflows/ci.yml` | The template's own check. It only runs in the template repository and does nothing here; add your own workflow beside it rather than editing it |
| `.claude/settings.json` | Blocks Claude Code from reading `.env`. Leave it in place |
| `.claude/skills/` | Skills: a `SKILL.md` directive plus the scripts it runs. `check-apis` ships as the example |
| `docs/doe-framework.md` | The Directive / Orchestration / Execution pattern the skills follow |
| `docs/screenshots/` | Screenshots of the live app for README's problem walkthrough. Retake them when a page they show changes |

**A route and a template are two halves of one page.** `app.py` decides *what*
the page says; the file in `templates/` decides *how it looks*. Changing the
wrong half produces no visible effect, and that is the most common confusion in
this project after the venv. When a change appears to do nothing, check which
half was edited.

## Layout

Flat. No `app/` package, no application factory, no ORM.

```
app.py            the Flask app: plain @app.route pages, and blueprint registration
database/         connection.py, schema.sql, seed_data.sql, schema.md, diagram/
blueprints/       one file per group of related pages
templates/        all Jinja templates, flat
static/css/       style.css
```

## Database

- Import it as `from database import get_connection`.
- `get_connection()` opens a **new** connection every call, and the caller
  closes it, in a `finally` block. Never cache one on `g`, never open one in a
  `before_request` hook.
- Use `conn.cursor(dictionary=True)` so rows come back as dicts. This project
  uses `mysql-connector-python`, not PyMySQL — `dictionary=True` is a
  `TypeError` on PyMySQL, so do not switch drivers.
- Use `%s` placeholders and pass the values as a tuple. Never build SQL with an
  f-string or string concatenation.
- Call `conn.commit()` after INSERT, UPDATE and DELETE.
- **Never add a "is the database configured?" check inside a route.** If there
  is no database, `get_connection()` raises `DatabaseNotConfigured` and `app.py`
  turns that into a friendly 503 page. That is deliberate: it keeps every
  blueprint clean enough to be copied as-is.

## Blueprints

- One file per feature: `blueprints/<thing>.py`.
- It defines `<thing>_bp = Blueprint("<thing>", __name__)`.
- Routes carry their own prefix (`@<thing>_bp.route("/<thing>")`), and `app.py`
  registers it with no `url_prefix`.
- Register it in `app.py`, and add a link in `templates/base.html`.
- When a new blueprint is asked for, base it on `blueprints/saved.py`, the
  project's own add / edit / delete blueprint (the kit's `examples.py` was
  removed in #13).

## Configuration

- Read environment variables inside functions, never at module import time.
- `DATABASE_URL` and `FLASK_SECRET_KEY`, plus one per API key named in
  `prd.md`. Every variable goes in `.env.example` (name only) and in
  `README.md`'s Configuration table. Do not invent others without being asked.
- Never commit `.env`, and never put a password in a file git tracks.
  `.gitignore` already blocks `.env` — leave that line in place.

## Secrets: handle the name, never the value

Everything you read or print goes into the conversation, which is sent to
the model and saved on the student's computer. So a secret you see has
leaked, even though nothing went wrong. Handle secrets by **name** only.

- **Never read `.env`** or print its contents. `.claude/settings.json` blocks
  the Read tool on it; do not work around that with `cat`, `grep`, `head` or
  similar. The student puts values into `.env` themselves, in the editor.
- **Never ask the student to paste a key into the chat.** Tell them to put it
  in `.env` and say the variable's name.
- **Moving a value to the server:** pass it inside the command and discard
  stdout, because `config:set` prints back every value it sets. Then confirm
  by name with `config:keys`:

  ```bash
  ssh dokku@iscs2.gcsu.edu config:set <app> "OMDB_API_KEY=$(grep -E '^OMDB_API_KEY=' .env | cut -d= -f2-)" > /dev/null
  ssh dokku@iscs2.gcsu.edu config:set <app> "DATABASE_URL=$(ssh dokku@iscs2.gcsu.edu mysql:url <db>)" > /dev/null
  ssh dokku@iscs2.gcsu.edu config:keys <app>
  ```

- **Never run `config:show`**, `mysql:url` on its own, or anything else that
  prints a value. To check whether something is set, use `config:keys`, and
  `/healthz` for the database.
- **Generating a secret** (such as `FLASK_SECRET_KEY`): write it straight into
  `.env` or `config:set` inside the command, without echoing it.
- **If a secret does appear** in the conversation or in a commit, say so
  plainly and tell the student to rotate it. Do not rewrite git history.

## Deploying

Two remotes, two different jobs, and **both** are needed every time.

| Remote | What it is for |
|---|---|
| `origin` | GitHub. The code and its history. This is what gets graded |
| `dokku` | The class server. This is what makes the site live |

The Dokku app name must **start with the student's netid, with dots turned into
dashes**. Signing in to iscs1 as `ava.dente` means apps named `ava-dente-…`.
An app name that does not start with their own netid is refused by the server.

This team has **one** app, `martin-marchetti-project`, created by Mayes
(netid `martin.marchetti`). Both partners add a `dokku` remote pointing at it;
nobody runs `apps:create` again.

```bash
# once per partner (the app already exists)
git remote add dokku dokku@iscs2.gcsu.edu:martin-marchetti-project

# every time the live site should catch up
git add .
git commit -m "Add the routes"
git push origin main    # the code, to GitHub
git push dokku main     # the site, to the class server
```

Pushing to `origin` does not update the live site, and pushing to `dokku` does
not save the work to GitHub. Both, every time.

`/healthz` on the live site proves the app is up, and reports whether
`DATABASE_URL` was actually picked up. Students may run `config:keys` (names
only) and `config:show` (prints values, including the database password) on
their own apps; prefer `config:keys`, and never echo a secret's value back
to them unprompted. A student may own ten apps and run four at once;
`ssh dokku@iscs2.gcsu.edu ps:stop <app>` frees a running slot without
destroying anything.

## When something breaks

| What they see | What it means | What to do |
|---|---|---|
| `ModuleNotFoundError: No module named 'flask'` | The venv is not active | Look for `(venv)` in the prompt; re-run the activate line |
| `Address already in use` | An older `python app.py` is still running | `Ctrl-C` it, or close that terminal |
| `jinja2.exceptions.TemplateNotFound` | The name in `render_template(...)` does not match the file in `templates/` | Compare the two, including the `.html` |
| `Permission denied (publickey)` | Their SSH key is not registered on iscs2 yet | Module 1 Lesson 4; not a code problem |
| `repository ... does not exist` | `apps:create` was skipped, or the app name has dots instead of dashes | Check the name starts with their netid, dashes only |
| `Everything up-to-date`, but the site is unchanged | Nothing was committed | `git add .` then `git commit` first |
| Deploy succeeds, site does not respond | `Procfile` misspelled — capital P, no extension | Check the filename, not the contents |
| A "No database yet" page | `DATABASE_URL` is not set on that app | `config:keys <app>` on the server; check `/healthz` |
| `CONFLICT` during `git pull` or a merge | Both partners changed the same lines | Read both sides with the student, keep the right one, commit. Never `--force` |
| `! [rejected] … (fetch first)` | The partner pushed first | `git pull`, then push again |
| `Access denied` from MySQL | Wrong password, or it contains `@ / # +` and was not percent-encoded | Percent-encode it (`@` becomes `%40`) |
| Anything else on the live site | — | `ssh dokku@iscs2.gcsu.edu logs <app-name>` |

## What not to change

`Procfile`, `gunicorn.conf.py` and `runtime.txt` are tuned for the class
server: a 256 MB container with half a CPU, and a pinned Python version so a
build that works in September still works in November. Changing them is how a
deploy stops working for reasons that are hard to find.

`requirements.txt` lists only what is actually imported. Do not add packages
speculatively, and do not run `pip freeze` into it.
