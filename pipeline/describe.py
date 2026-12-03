"""
Step 4 — Write a short description for each area, using ONLY database fields.

Inputs per area: name, land_type, agency, county, acres, activities, and the
nearest city from the `cities` table (ST_Distance_Sphere), with direction.
Nothing else is assumed: no species, trail names, or amenities. If a field is
missing, the sentence is written without it.

Only rows with description_source = 'template' are touched, so descriptions
you've edited by hand (description_source = 'manual') are never overwritten.

Run alone (e.g. after editing templates):  python pipeline/describe.py
"""
import hashlib
import json
import math
import re

from sqlalchemy import text

# Nearest city per area, via a LATERAL subquery. ST_Distance_Sphere returns meters.
# ST_Latitude/ST_Longitude are used instead of ST_X/ST_Y, whose meaning depends
# on SRID 4326's lat-lng axis order.
AREAS_SQL = text("""
    SELECT a.id, a.source_key, a.name, a.land_type, a.agency, a.county, a.acres,
           (SELECT JSON_ARRAYAGG(ac.slug) FROM area_activities aa
            JOIN activities ac ON ac.id = aa.activity_id
            WHERE aa.area_id = a.id) AS activities,
           a.description,
           ST_Latitude(a.centroid) AS lat, ST_Longitude(a.centroid) AS lng,
           nc.city, nc.dist_m, nc.city_lat, nc.city_lng
    FROM areas a
    LEFT JOIN LATERAL (
        SELECT c.name AS city,
               ST_Distance_Sphere(a.centroid, c.location) AS dist_m,
               ST_Latitude(c.location) AS city_lat,
               ST_Longitude(c.location) AS city_lng
        FROM cities c
        ORDER BY dist_m
        LIMIT 1
    ) AS nc ON TRUE
    WHERE a.description_source = 'template'
""")

UPDATE_SQL = text("""
    UPDATE areas SET description = :description
    WHERE id = :id AND description_source = 'template'
""")

# How each land_type reads in a sentence. Add entries when you add land types.
TYPE_PHRASES = {
    "Wildlife Management Area": "wildlife management area",
    "Public Fishing Area": "public fishing area",
    "State Park": "state park",
    "State Historic Site": "state historic site",
    "National Forest": "national forest",
    "National Wildlife Refuge": "national wildlife refuge",
    "National Park Unit": "national park site",
    "Corps of Engineers Land": "Army Corps of Engineers property",
    "Natural Area": "natural area",
    "Local Park": "local park",
    "State Conservation Land": "state conservation property",
    "Federal Land": "federal public land area",
    "Conservation Land": "conservation property",
    "Other Public Land": "public land area",
}

DIRECTIONS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


# ---------------------------------------------------------------------------
# Small text helpers
# ---------------------------------------------------------------------------
def join_and(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def article(word):
    """'a' or 'an' for the next word, including numbers (an 8,000-acre / an 11-acre)."""
    w = word.lower()
    if w[:1] in "aeiou" or w.startswith("8") or re.match(r"(11|18)(\D|$)", w):
        return "an"
    return "a"


def compass(from_lat, from_lng, to_lat, to_lng):
    """8-point compass direction from the first point to the second."""
    p1, p2 = math.radians(from_lat), math.radians(to_lat)
    dl = math.radians(to_lng - from_lng)
    bearing = math.degrees(math.atan2(math.sin(dl) * math.cos(p2),
                                      math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)))
    return DIRECTIONS[int(((bearing + 360) % 360 + 22.5) // 45) % 8]


def county_phrase(county):
    names = [re.sub(r"\s+County$", "", c.strip()) for c in (county or "").split(",") if c.strip()]
    if not names:
        return ""
    if len(names) == 1:
        return f"in {names[0]} County"
    if len(names) <= 3:
        return f"in {join_and(names)} counties"
    return f"across {len(names)} counties"


def distance_phrase(row):
    if not row.get("city") or row.get("dist_m") is None:
        return ""
    miles = float(row["dist_m"]) / 1609.344
    if miles < 3:
        return f"near {row['city']}"
    rounded = round(miles) if miles < 15 else int(5 * round(miles / 5))
    direction = compass(row["city_lat"], row["city_lng"], row["lat"], row["lng"])
    return f"about {rounded} miles {direction} of {row['city']}"


def is_dnr(agency):
    a = (agency or "").lower()
    return "georgia dnr" in a or "georgia department of natural resources" in a or "wildlife resources" in a


def pick(options, seed, salt):
    """Deterministic variant choice so re-runs produce the same text."""
    return options[(seed // (salt or 1)) % len(options)]


# ---------------------------------------------------------------------------
# Description builder
# ---------------------------------------------------------------------------
def generate_description(row):
    name = row["name"]
    seed = int(hashlib.sha1(row["source_key"].encode("utf-8")).hexdigest(), 16)
    type_text = TYPE_PHRASES.get(row.get("land_type"), (row.get("land_type") or "public area").lower())
    acres = f"{round(float(row['acres'])):,}" if row.get("acres") else None
    where = county_phrase(row.get("county"))
    near = distance_phrase(row)
    activities = row.get("activities") or []
    agency = row.get("agency")

    # Sentence 1: what and where
    size_type = f"{acres}-acre {type_text}" if acres else type_text
    variant_a = f"{name} is {article(size_type)} {size_type}" + (f" {where}" if where else "") + (f", {near}" if near else "") + "."
    options = [variant_a]
    if acres:
        options.append(f"Covering about {acres} acres" + (f" {where}" if where else "") +
                       f", {name} is {article(type_text)} {type_text}" + (f" {near}" if near else "") + ".")
    if where.startswith("in ") or (not where and near):
        lead = " ".join(p for p in (where, near) if p)
        options.append(f"Located {lead}, {name} is {article(size_type)} {size_type}.")
    sentences = [pick(options, seed, 1)]

    # Sentence 2: who manages it and what you can do there
    acts = join_and(activities)
    if agency and acts:
        sentences.append(pick([
            f"It's managed by the {agency} and is open for {acts}.",
            f"The {agency} manages the property, which is open for {acts}.",
            f"Managed by the {agency}, it's open for {acts}.",
        ], seed, 7))
    elif agency:
        sentences.append(f"It's managed by the {agency}.")
    elif acts:
        sentences.append(f"It's open for {acts}.")

    # Sentence 3: a pointer to the rules (no invented details)
    if "hunting" in activities and is_dnr(agency):
        tip = pick(["Check DNR's website for current seasons and regulations.",
                    "Check the Georgia DNR's current seasons and regulations before you go."], seed, 13)
    elif "hunting" in activities:
        tip = (f"Check current hunting seasons and regulations with the {agency} before you go."
               if agency else "Check current hunting seasons and regulations before you go.")
    elif "fishing" in activities:
        tip = "Check current fishing regulations before you go."
    elif agency:
        tip = pick([f"Check with the {agency} for current hours and access rules before you visit.",
                    "Check the managing agency's website for current hours and access information."], seed, 13)
    else:
        tip = None
    if tip:
        sentences.append(tip)

    return " ".join(sentences)


def update_descriptions(engine):
    """Regenerate template descriptions. Returns (written, manual_kept)."""
    with engine.connect() as conn:
        rows = [dict(r) for r in conn.execute(AREAS_SQL).mappings()]
        manual = conn.execute(text("SELECT COUNT(*) FROM areas WHERE description_source = 'manual'")).scalar()

    updates = []
    for row in rows:
        if isinstance(row["activities"], (str, bytes)):
            row["activities"] = json.loads(row["activities"])
        description = generate_description(row)
        if description != row["description"]:
            updates.append({"id": row["id"], "description": description})

    if updates:
        with engine.begin() as conn:
            conn.execute(UPDATE_SQL, updates)
    return len(updates), manual


if __name__ == "__main__":
    from db import get_engine

    written, kept = update_descriptions(get_engine(pool_size=1))
    print(f"Descriptions updated: {written}; manual descriptions left alone: {kept}")
