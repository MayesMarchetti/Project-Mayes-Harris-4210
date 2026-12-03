"""The map's data: a JSON API over the `areas` and `cities` tables.

The map page itself is plain HTML (templates/index.html). After it loads, the
JavaScript in static/js/app.js calls these routes and draws what comes back:

    GET /api/cities                    every city, for the dropdown
    GET /api/areas?city=&radius=&activities=hunting,fishing&agency=dnr&min_acres=1000
                                       areas matching the filters (no boundaries)
    GET /api/areas/<id>                one area, with its boundary and description
    GET /api/areas/geojson?bbox=minLng,minLat,maxLng,maxLat&activities=&agency=&min_acres=
                                       boundary polygons inside the visible map

It also has one HTML page (Core C3):

    GET /areas/<id>                    the area page, templates/area.html

and one template function for that page's mini-map (Nice-to-have N3):

    area_gauge_point(area)             the nearest cached river gauge's name and location

Same shape as every blueprint here: a new connection per request, closed in
a finally block, %s placeholders, and every query written out in full.

About coordinates: MySQL stores SRID 4326 as latitude-then-longitude, while
GeoJSON is longitude-then-latitude. So locations come out through
ST_Latitude/ST_Longitude and ST_AsGeoJSON, and the bbox goes in through
ST_GeomFromGeoJSON, never as hand-written WKT.

About activities (Core C1): an area's tags live in the area_activities junction
table. Every query below gets them the same two ways:

  * to SHOW them, a subquery collects the slugs into a JSON list -
      (SELECT JSON_ARRAYAGG(ac.slug) FROM area_activities aa
       JOIN activities ac ON ac.id = aa.activity_id WHERE aa.area_id = a.id)
    so the JavaScript still receives "activities": ["hunting", "fishing"].
  * to FILTER by them, EXISTS keeps an area if at least one of its tags is in
    the chosen list - FIND_IN_SET(ac.slug, 'hunting,fishing'). The list was
    already checked against ACTIVITIES, and it is still passed as a %s value.

About agency and size (Nice-to-have N4): `agency` is one of the AGENCY_GROUPS
keys, and every query keeps an area whose agency is one of that group's names -
FIND_IN_SET(a.agency, 'name,name'), passed as a %s value. An empty list means
any agency. `min_acres` keeps areas at least that big; 0 keeps them all.
"""

import json
import math
from decimal import Decimal

from flask import Blueprint, abort, jsonify, render_template, request

from blueprints.conditions import GAUGE_RADIUS_MILES
from database import get_connection

areas_bp = Blueprint("areas", __name__)

ACTIVITIES = ("hunting", "fishing", "hiking")
DEFAULT_RADIUS_MILES = 25
MAX_RADIUS_MILES = 300
METERS_PER_MILE = 1609.344
MAX_POLYGONS = 1500      # per /api/areas/geojson request; raise it if the map looks incomplete
GEOJSON_DECIMALS = 6     # ~0.1 m precision, plenty for a web map
MAX_MIN_ACRES = 1_000_000

# The "Managed by" choices on the map, and the areas.agency names each one
# covers. DNR is spelled two ways in the source data, so it needs both.
# None of these names contain a comma, which FIND_IN_SET would split on.
AGENCY_GROUPS = {
    "dnr": ("Georgia Department of Natural Resources",
            "Georgia DNR Wildlife Resources Division"),
    "federal": ("U.S. Army Corps of Engineers", "U.S. Fish and Wildlife Service",
                "National Park Service", "USDA Forest Service"),
    "local": ("county government", "city government",
              "Other or Unknown Local Government"),
}


# --- Checking the query string ---------------------------------------------
# Bad input gets a 400 with a JSON message, never a database error.
@areas_bp.errorhandler(400)
def bad_request(error):
    return jsonify(error=error.description), 400


def read_activities():
    """No `activities` parameter means all of them; an empty one means none."""
    raw = request.args.get("activities")
    if raw is None:
        return list(ACTIVITIES)
    wanted = {value.strip().lower() for value in raw.split(",") if value.strip()}
    unknown = sorted(wanted - set(ACTIVITIES))
    if unknown:
        abort(400, description=f"Unknown activities: {', '.join(unknown)}. Allowed: {', '.join(ACTIVITIES)}.")
    return [a for a in ACTIVITIES if a in wanted]


def read_number(name, low, high, convert=float):
    raw = request.args.get(name)
    if raw in (None, ""):
        return None
    try:
        value = convert(raw)
    except ValueError:
        abort(400, description=f"'{name}' must be a number.")
    if not math.isfinite(value) or not low <= value <= high:
        abort(400, description=f"'{name}' must be between {low} and {high}.")
    return value


def read_agency():
    """The chosen group's agency names, comma-separated, or "" for any."""
    raw = request.args.get("agency", "").strip().lower()
    if raw in ("", "any"):
        return ""
    if raw not in AGENCY_GROUPS:
        abort(400, description=f"Unknown agency: {raw}. Allowed: any, {', '.join(AGENCY_GROUPS)}.")
    return ",".join(AGENCY_GROUPS[raw])


def read_min_acres():
    """The smallest area to keep, in acres. None or empty means no minimum."""
    return read_number("min_acres", 0, MAX_MIN_ACRES) or 0


def read_bbox():
    parts = request.args.get("bbox", "").split(",")
    if len(parts) != 4:
        abort(400, description="bbox must be minLng,minLat,maxLng,maxLat.")
    try:
        min_lng, min_lat, max_lng, max_lat = (float(p) for p in parts)
    except ValueError:
        abort(400, description="bbox values must be numbers.")
    if not (-180 <= min_lng < max_lng <= 180 and -90 <= min_lat < max_lat <= 90):
        abort(400, description="bbox is out of range, or a min is not below its max.")
    return min_lng, min_lat, max_lng, max_lat


def clean_row(row):
    """Make one database row safe to send as JSON.

    JSON columns (and ST_AsGeoJSON) come back from the driver as text, so they
    are parsed here; DECIMAL acreage becomes a plain number.
    """
    out = {}
    for key, value in row.items():
        if isinstance(value, (bytes, bytearray)):
            value = value.decode("utf-8")
        if key in ("activities", "sources", "boundary", "geojson") and isinstance(value, str):
            value = json.loads(value)
        elif isinstance(value, Decimal):
            value = float(value)
        elif hasattr(value, "isoformat"):
            value = value.isoformat()
        out[key] = value
    return out


# --- Routes -----------------------------------------------------------------
@areas_bp.route("/api/cities")
def list_cities():
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, county, "
            "ST_Latitude(location) AS lat, ST_Longitude(location) AS lng "
            "FROM cities ORDER BY name"
        )
        rows = cursor.fetchall()
    finally:
        conn.close()
    return jsonify(cities=[clean_row(r) for r in rows])


@areas_bp.route("/api/areas")
def list_areas():
    activities = read_activities()
    city_id = read_number("city", 1, 2**31 - 1, int)
    radius = read_number("radius", 1, MAX_RADIUS_MILES) or DEFAULT_RADIUS_MILES
    agencies = read_agency()
    min_acres = read_min_acres()
    if not activities:
        return jsonify(areas=[], count=0)

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        if city_id is None:
            # Statewide: every area offering at least one of the chosen activities,
            # managed by the chosen agency (if any) and at least min_acres big.
            cursor.execute(
                "SELECT a.id, a.name, a.land_type, a.agency, a.county, a.acres, a.url, "
                "(SELECT JSON_ARRAYAGG(ac.slug) FROM area_activities aa "
                "JOIN activities ac ON ac.id = aa.activity_id WHERE aa.area_id = a.id) AS activities, "
                "ST_Latitude(a.centroid) AS lat, ST_Longitude(a.centroid) AS lng, "
                "NULL AS distance_mi "
                "FROM areas a "
                "WHERE EXISTS (SELECT 1 FROM area_activities aa JOIN activities ac ON ac.id = aa.activity_id "
                "WHERE aa.area_id = a.id AND FIND_IN_SET(ac.slug, %s)) "
                "AND (%s = '' OR FIND_IN_SET(a.agency, %s)) "
                "AND a.acres >= %s "
                "ORDER BY a.name",
                (",".join(activities), agencies, agencies, min_acres),
            )
        else:
            cursor.execute("SELECT id FROM cities WHERE id = %s", (city_id,))
            if cursor.fetchone() is None:
                abort(404)
            # Near a city: ST_Distance_Sphere measures in meters along the
            # Earth's surface, from each area's center to the city.
            cursor.execute(
                "SELECT a.id, a.name, a.land_type, a.agency, a.county, a.acres, a.url, "
                "(SELECT JSON_ARRAYAGG(ac.slug) FROM area_activities aa "
                "JOIN activities ac ON ac.id = aa.activity_id WHERE aa.area_id = a.id) AS activities, "
                "ST_Latitude(a.centroid) AS lat, ST_Longitude(a.centroid) AS lng, "
                "ST_Distance_Sphere(a.centroid, c.location) / %s AS distance_mi "
                "FROM areas a JOIN cities c ON c.id = %s "
                "WHERE ST_Distance_Sphere(a.centroid, c.location) <= %s "
                "AND EXISTS (SELECT 1 FROM area_activities aa JOIN activities ac ON ac.id = aa.activity_id "
                "WHERE aa.area_id = a.id AND FIND_IN_SET(ac.slug, %s)) "
                "AND (%s = '' OR FIND_IN_SET(a.agency, %s)) "
                "AND a.acres >= %s "
                "ORDER BY distance_mi",
                (METERS_PER_MILE, city_id, radius * METERS_PER_MILE, ",".join(activities),
                 agencies, agencies, min_acres),
            )
        rows = cursor.fetchall()
    finally:
        conn.close()
    areas = [clean_row(r) for r in rows]
    return jsonify(areas=areas, count=len(areas))


@areas_bp.route("/api/areas/geojson")
def areas_geojson():
    min_lng, min_lat, max_lng, max_lat = read_bbox()
    activities = read_activities()
    agencies = read_agency()
    min_acres = read_min_acres()
    if not activities:
        return jsonify(type="FeatureCollection", features=[], truncated=False)

    # The visible map rectangle, written as GeoJSON (longitude first).
    bbox = {"type": "Polygon", "coordinates": [[
        [min_lng, min_lat], [max_lng, min_lat], [max_lng, max_lat], [min_lng, max_lat], [min_lng, min_lat],
    ]]}

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        # MBRIntersects can use the SPATIAL INDEX on boundary, so only areas
        # near the visible map are read. Largest first, so small ones draw on top.
        cursor.execute(
            "SELECT a.id, a.name, a.land_type, ST_AsGeoJSON(a.boundary, %s) AS geojson, "
            "(SELECT JSON_ARRAYAGG(ac.slug) FROM area_activities aa "
            "JOIN activities ac ON ac.id = aa.activity_id WHERE aa.area_id = a.id) AS activities "
            "FROM areas a "
            "WHERE MBRIntersects(a.boundary, ST_GeomFromGeoJSON(%s, 1, 4326)) "
            "AND EXISTS (SELECT 1 FROM area_activities aa JOIN activities ac ON ac.id = aa.activity_id "
            "WHERE aa.area_id = a.id AND FIND_IN_SET(ac.slug, %s)) "
            "AND (%s = '' OR FIND_IN_SET(a.agency, %s)) "
            "AND a.acres >= %s "
            "ORDER BY a.acres DESC "
            "LIMIT %s",
            (GEOJSON_DECIMALS, json.dumps(bbox), ",".join(activities),
             agencies, agencies, min_acres, MAX_POLYGONS + 1),
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    features = []
    for row in rows[:MAX_POLYGONS]:
        row = clean_row(row)
        features.append({
            "type": "Feature",
            "id": row["id"],
            "geometry": row["geojson"],
            "properties": {"id": row["id"], "name": row["name"], "land_type": row["land_type"],
                           "activities": row["activities"]},
        })
    return jsonify(type="FeatureCollection", features=features, truncated=len(rows) > MAX_POLYGONS)


@areas_bp.route("/api/areas/<int:area_id>")
def area_detail(area_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT a.id, a.source_key, a.name, a.land_type, a.agency, a.county, a.acres, "
            "ST_Latitude(a.centroid) AS lat, ST_Longitude(a.centroid) AS lng, "
            "ST_AsGeoJSON(a.boundary, %s) AS boundary, "
            "(SELECT JSON_ARRAYAGG(ac.slug) FROM area_activities aa "
            "JOIN activities ac ON ac.id = aa.activity_id WHERE aa.area_id = a.id) AS activities, "
            "a.description, a.description_source, a.url, a.phone, a.sources, a.last_updated "
            "FROM areas a WHERE a.id = %s",
            (GEOJSON_DECIMALS, area_id),
        )
        row = cursor.fetchone()
    finally:
        conn.close()
    if row is None:
        abort(404)
    return jsonify(clean_row(row))


# --- The area page (Core C3) --------------------------------------------------
# A real page, not JSON: it can be texted to someone and opens without signing
# in. Harris's forecast and river panels go in through templates/_conditions.html.
ACTIVITY_LABELS = {"hunting": "Hunting", "fishing": "Fishing", "hiking": "Hiking"}


@areas_bp.route("/areas/<int:area_id>")
def area_page(area_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT a.id, a.name, a.land_type, a.agency, a.county, a.acres, "
            "ST_Latitude(a.centroid) AS lat, ST_Longitude(a.centroid) AS lng, "
            "(SELECT JSON_ARRAYAGG(ac.slug) FROM area_activities aa "
            "JOIN activities ac ON ac.id = aa.activity_id WHERE aa.area_id = a.id) AS activities, "
            "a.description, a.url, a.phone, "
            "ST_AsGeoJSON(a.boundary, %s) AS boundary "   # for the mini-map (N3)
            "FROM areas a WHERE a.id = %s",
            (GEOJSON_DECIMALS, area_id),
        )
        row = cursor.fetchone()
    finally:
        conn.close()
    if row is None:
        # No such area: the site's normal "Page not found" page, not an error.
        abort(404)
    area = clean_row(row)
    return render_template("area.html", area=area, activity_labels=ACTIVITY_LABELS)


@areas_bp.app_template_global()
def area_gauge_point(area):
    """The mini-map's gauge marker (N3): the nearest river gauge's name, lat and
    lng, or None if there is none within GAUGE_RADIUS_MILES.

    It only reads river_gauges, Harris's USGS cache, and never calls USGS. It
    uses Harris's own GAUGE_RADIUS_MILES, so the marker is always the gauge the
    river panel shows. area.html calls it in its scripts block, which renders
    after _conditions.html, so on an area's first visit the river panel has
    already found and saved the gauge.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT g.name, ST_Latitude(g.location) AS lat, ST_Longitude(g.location) AS lng "
            "FROM river_gauges g JOIN areas a ON a.id = %s "
            "WHERE ST_Distance_Sphere(g.location, a.centroid) <= %s "
            "ORDER BY ST_Distance_Sphere(g.location, a.centroid) LIMIT 1",
            (area["id"], GAUGE_RADIUS_MILES * METERS_PER_MILE),
        )
        row = cursor.fetchone()
    finally:
        conn.close()
    return clean_row(row) if row else None
