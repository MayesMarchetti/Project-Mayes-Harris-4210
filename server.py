"""
Georgia Outdoors web server: serves the static site and a JSON API backed by MySQL.

    python server.py        ->  http://localhost:8000

Settings come from .env (see .env.example). Optional: PORT, FLASK_DEBUG=1.

API
  GET /api/cities
  GET /api/areas?city=<id>&radius=<miles>&activities=hunting,fishing
  GET /api/areas/<id>
  GET /api/areas/geojson?bbox=minLng,minLat,maxLng,maxLat&activities=...

All SQL uses bound parameters. Where a query is assembled with an f-string,
only fixed SQL fragments defined in this file are inserted, never user input.
"""
import json
import math
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory
from sqlalchemy import text
from werkzeug.exceptions import HTTPException

from pipeline.db import get_engine

ROOT = Path(__file__).resolve().parent
ACTIVITIES = ("hunting", "fishing", "hiking")
DEFAULT_RADIUS_MILES = 25
MAX_RADIUS_MILES = 300
METERS_PER_MILE = 1609.344
MAX_POLYGONS = 1500      # per /api/areas/geojson request; raise it if your map looks incomplete
GEOJSON_DECIMALS = 6     # ~0.1 m precision, plenty for display

app = Flask(__name__, static_folder=None)
engine = get_engine(pool_size=5, max_overflow=10)   # connection pool shared by all requests


# ---------------------------------------------------------------------------
# Static site. Only these folders are served, so .env, raw_data/, and the
# pipeline code are never exposed.
# ---------------------------------------------------------------------------
@app.get("/")
def index():
    return send_from_directory(ROOT, "index.html")


@app.get("/<any(css, js):folder>/<path:filename>")
def static_files(folder, filename):
    return send_from_directory(ROOT / folder, filename)


@app.get("/data/georgia-boundary.geojson")
def state_boundary():
    return send_from_directory(ROOT / "data", "georgia-boundary.geojson", mimetype="application/geo+json")


# ---------------------------------------------------------------------------
# Helpers: validation and row conversion
# ---------------------------------------------------------------------------
@app.errorhandler(HTTPException)
def handle_http_error(err):
    if request.path.startswith("/api/"):
        return jsonify(error=err.description), err.code
    return err


def bad_request(message):
    abort(400, description=message)


def parse_activities():
    """None (param absent) -> all activities; an empty value -> no activities."""
    raw = request.args.get("activities")
    if raw is None:
        return list(ACTIVITIES)
    values = {v.strip().lower() for v in raw.split(",") if v.strip()}
    unknown = sorted(values - set(ACTIVITIES))
    if unknown:
        bad_request(f"Unknown activities: {', '.join(unknown)}. Allowed: {', '.join(ACTIVITIES)}.")
    return [a for a in ACTIVITIES if a in values]


def parse_number(name, low, high, cast=float):
    raw = request.args.get(name)
    if raw in (None, ""):
        return None
    try:
        value = cast(raw)
    except ValueError:
        bad_request(f"'{name}' must be a number.")
    if not math.isfinite(value) or not low <= value <= high:
        bad_request(f"'{name}' must be between {low} and {high}.")
    return value


def parse_bbox():
    parts = request.args.get("bbox", "").split(",")
    if len(parts) != 4:
        bad_request("bbox must be minLng,minLat,maxLng,maxLat.")
    try:
        min_lng, min_lat, max_lng, max_lat = (float(p) for p in parts)
    except ValueError:
        bad_request("bbox values must be numbers.")
    if not all(math.isfinite(v) for v in (min_lng, min_lat, max_lng, max_lat)):
        bad_request("bbox values must be finite numbers.")
    if not (-180 <= min_lng < max_lng <= 180 and -90 <= min_lat < max_lat <= 90):
        bad_request("bbox is out of range or min >= max.")
    return min_lng, min_lat, max_lng, max_lat


def load_json(value):
    return json.loads(value) if isinstance(value, (str, bytes)) else value


def to_jsonable(row, json_fields=()):
    out = {}
    for key, value in row.items():
        if key in json_fields:
            value = load_json(value)
        elif isinstance(value, Decimal):
            value = float(value)
        elif isinstance(value, datetime):
            value = value.isoformat()
        out[key] = value
    return out


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
@app.get("/api/cities")
def list_cities():
    sql = text("""
        SELECT id, name, county, ST_Latitude(location) AS lat, ST_Longitude(location) AS lng
        FROM cities ORDER BY name
    """)
    with engine.connect() as conn:
        rows = conn.execute(sql).mappings().all()
    return jsonify(cities=[to_jsonable(r) for r in rows])


@app.get("/api/areas")
def list_areas():
    activities = parse_activities()
    city_id = parse_number("city", 1, 2**31 - 1, int)
    radius = parse_number("radius", 1, MAX_RADIUS_MILES)
    if not activities:
        return jsonify(areas=[], count=0)

    params = {"activities": json.dumps(activities)}
    join_sql = where_sql = ""
    distance_sql = "NULL"
    order_sql = "a.name"
    if city_id is not None:
        with engine.connect() as conn:
            if conn.execute(text("SELECT 1 FROM cities WHERE id = :id"), {"id": city_id}).first() is None:
                abort(404, description="Unknown city.")
        params.update(city_id=city_id, radius_m=(radius or DEFAULT_RADIUS_MILES) * METERS_PER_MILE,
                      meters_per_mile=METERS_PER_MILE)
        join_sql = "JOIN cities c ON c.id = :city_id"
        distance_sql = "ST_Distance_Sphere(a.centroid, c.location) / :meters_per_mile"
        where_sql = "AND ST_Distance_Sphere(a.centroid, c.location) <= :radius_m"
        order_sql = "distance_mi"

    # Summary fields only (no boundary) to keep the response small.
    sql = text(f"""
        SELECT a.id, a.name, a.land_type, a.agency, a.county, a.acres, a.activities, a.url,
               ST_Latitude(a.centroid) AS lat, ST_Longitude(a.centroid) AS lng,
               {distance_sql} AS distance_mi
        FROM areas a {join_sql}
        WHERE JSON_OVERLAPS(a.activities, CAST(:activities AS JSON)) {where_sql}
        ORDER BY {order_sql}
    """)
    with engine.connect() as conn:
        rows = conn.execute(sql, params).mappings().all()
    areas = [to_jsonable(r, json_fields=("activities",)) for r in rows]
    return jsonify(areas=areas, count=len(areas))


@app.get("/api/areas/geojson")
def areas_geojson():
    min_lng, min_lat, max_lng, max_lat = parse_bbox()
    activities = parse_activities()
    if not activities:
        return jsonify(type="FeatureCollection", features=[], truncated=False)

    # The bbox is built as GeoJSON ([lng, lat]) and parsed by ST_GeomFromGeoJSON,
    # which handles SRID 4326's lat-lng axis order for us.
    bbox = {"type": "Polygon", "coordinates": [[
        [min_lng, min_lat], [max_lng, min_lat], [max_lng, max_lat], [min_lng, max_lat], [min_lng, min_lat],
    ]]}
    sql = text("""
        SELECT id, name, land_type, activities, ST_AsGeoJSON(boundary, :decimals) AS geojson
        FROM areas
        WHERE MBRIntersects(boundary, ST_GeomFromGeoJSON(:bbox, 1, 4326))
          AND JSON_OVERLAPS(activities, CAST(:activities AS JSON))
        ORDER BY acres DESC          -- large areas first, so small ones draw on top
        LIMIT :limit
    """)
    params = {"bbox": json.dumps(bbox), "activities": json.dumps(activities),
              "decimals": GEOJSON_DECIMALS, "limit": MAX_POLYGONS + 1}
    with engine.connect() as conn:
        rows = conn.execute(sql, params).mappings().all()

    features = [{
        "type": "Feature",
        "id": r["id"],
        "geometry": load_json(r["geojson"]),
        "properties": {"id": r["id"], "name": r["name"], "land_type": r["land_type"],
                       "activities": load_json(r["activities"])},
    } for r in rows[:MAX_POLYGONS]]
    return jsonify(type="FeatureCollection", features=features, truncated=len(rows) > MAX_POLYGONS)


@app.get("/api/areas/<int:area_id>")
def area_detail(area_id):
    sql = text("""
        SELECT id, source_key, name, land_type, agency, county, acres,
               ST_Latitude(centroid) AS lat, ST_Longitude(centroid) AS lng,
               ST_AsGeoJSON(boundary, :decimals) AS boundary,
               activities, activity_confidence, activity_rules,
               description, description_source, url, phone, sources, last_updated
        FROM areas WHERE id = :id
    """)
    with engine.connect() as conn:
        row = conn.execute(sql, {"id": area_id, "decimals": GEOJSON_DECIMALS}).mappings().first()
    if row is None:
        abort(404, description="Area not found.")
    return jsonify(to_jsonable(row, json_fields=("boundary", "activities", "activity_rules", "sources")))


if __name__ == "__main__":
    port = int(os.getenv("PORT") or 8000)
    print(f"Georgia Outdoors running at http://localhost:{port}")
    app.run(host="127.0.0.1", port=port, debug=os.getenv("FLASK_DEBUG") == "1")
