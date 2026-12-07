"""Conditions on the area page: the weather.gov forecast (Core C5).

The area page (templates/area.html) is Mayes's. Harris's panels go into it
through {% include "_conditions.html" %}, so this file never touches Mayes's
route. Instead it gives the templates one function, area_forecast(area), which
_conditions.html calls to get the forecast for the area on the page.

How area_forecast() decides what to show, in order:

  1. The cache. If weather_forecasts has a row for this area that is less than
     an hour old, use it. No call to weather.gov at all.
  2. weather.gov:
       /points/{lat},{lon}                 which forecast grid square is this?
       /gridpoints/{office}/{x},{y}/forecast   that square's forecast
     The grid square is saved with the forecast, so once an area has a row,
     /points is skipped and a refresh is one call, not two. Every call sends
     a User-Agent (weather.gov refuses requests without one) and gives up
     after 5 seconds.
  3. Save what came back in weather_forecasts, so the next visitor within the
     hour gets it from step 1.

If weather.gov is down, slow or sends something unexpected, the last saved
forecast is shown, labelled with its time ("stale"). If there is none, it
returns None and the panel says "Forecast unavailable right now". An API is
never allowed to make the page crash.
"""

import json
import math
import statistics
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app

from database import get_connection

conditions_bp = Blueprint("conditions", __name__)

WEATHER_API = "https://api.weather.gov"
USER_AGENT = "GeorgiaOutdoors (CBIS 4210 class project)"
TIMEOUT_SECONDS = 5
PERIODS_SHOWN = 6
GEORGIA_TIME = ZoneInfo("America/New_York")


def _get_json(url):
    """Call one weather.gov URL and return its JSON as a Python dict."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def _find_grid(lat, lng):
    """Which weather.gov forecast grid square a point is in. One call."""
    # weather.gov wants at most 4 decimal places in the point.
    point = _get_json(f"{WEATHER_API}/points/{lat:.4f},{lng:.4f}")["properties"]
    return point["gridId"], point["gridX"], point["gridY"]


def _fetch_forecast(grid_id, grid_x, grid_y):
    """One grid square's forecast. One call. Returns (periods, updated)."""
    forecast = _get_json(
        f"{WEATHER_API}/gridpoints/{grid_id}/{grid_x},{grid_y}/forecast"
    )["properties"]

    # updateTime looks like "2026-12-01T11:11:40+00:00": weather.gov's own
    # "this forecast was written at" time, stored as UTC without the offset.
    updated = datetime.fromisoformat(forecast["updateTime"]).replace(tzinfo=None)
    return forecast["periods"], updated


def _weekend_periods(periods):
    """The coming weekend's periods (Saturday and Sunday, day and night), in
    order. On a Saturday or Sunday it is this weekend's periods still to come.
    Used for the forecast panel (#60) and N1's badge."""
    weekend = []
    for period in periods:
        try:
            start = datetime.fromisoformat(period["startTime"])
        except (KeyError, TypeError, ValueError):
            continue
        if start.weekday() >= 5:  # 5 is Saturday, 6 is Sunday
            weekend.append(period)
        elif weekend:
            break  # the weekend is over: do not count the one after it
    return weekend


def _weekend_rain(periods):
    """The highest chance of rain, in percent, across the coming weekend's
    periods, or None if the forecast has none. weather.gov leaves the chance
    empty when there is none, so that counts as 0. Used by N1's "Good to go"
    badge on My areas."""
    chances = [
        (period.get("probabilityOfPrecipitation") or {}).get("value") or 0
        for period in _weekend_periods(periods)
    ]
    return max(chances) if chances else None


@conditions_bp.app_template_global()
def area_forecast(area):
    """The forecast panel's data for one area, or None if there is none.

    Returns {"periods": [...the next 6 periods, then the weekend...], "as_of": "9:42 AM, Dec 01",
    "stale": False}. "stale" is True when weather.gov did not answer and this
    is the last forecast saved. app_template_global() is what lets
    _conditions.html call this by name.
    """
    stale = False

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)

        # 1. The cache: this area's saved forecast, however old, and whether
        # it was fetched in the last hour (fresh is 1 or 0).
        cursor.execute(
            "SELECT grid_id, grid_x, grid_y, periods, "
            "UNIX_TIMESTAMP(fetched_at) AS fetched, "
            "fetched_at > NOW() - INTERVAL 1 HOUR AS fresh "
            "FROM weather_forecasts WHERE area_id = %s",
            (area["id"],),
        )
        cached = cursor.fetchone()

        if cached is None or not cached["fresh"]:
            # 2. Never fetched, or more than an hour old: ask weather.gov.
            try:
                if cached is None:
                    grid_id, grid_x, grid_y = _find_grid(area["lat"], area["lng"])
                else:
                    # The grid square was saved last time: skip /points.
                    grid_id, grid_x, grid_y = cached["grid_id"], cached["grid_x"], cached["grid_y"]
                periods, updated = _fetch_forecast(grid_id, grid_x, grid_y)
            except (OSError, ValueError, KeyError, TypeError) as error:
                # OSError covers no connection, a bad URL, an error status and
                # the 5-second timeout; ValueError, KeyError and TypeError
                # cover a reply that is not the JSON we expected.
                current_app.logger.warning(
                    "weather.gov failed for area %s: %s", area["id"], error
                )
                if cached is None:
                    return None
                stale = True  # show the last saved forecast, with its time
            else:
                # 3. Save it. One row per area, so a second save replaces the
                # first. fetched_at is set by hand on the update because MySQL
                # only refreshes it automatically when another column changed.
                cursor.execute(
                    "INSERT INTO weather_forecasts "
                    "(area_id, grid_id, grid_x, grid_y, periods, nws_updated_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE grid_id = VALUES(grid_id), "
                    "grid_x = VALUES(grid_x), grid_y = VALUES(grid_y), "
                    "periods = VALUES(periods), nws_updated_at = VALUES(nws_updated_at), "
                    "fetched_at = CURRENT_TIMESTAMP",
                    (area["id"], grid_id, grid_x, grid_y, json.dumps(periods), updated),
                )
                conn.commit()

                # Read the row back, so a fresh forecast and a cached one take
                # the same path below.
                cursor.execute(
                    "SELECT periods, UNIX_TIMESTAMP(fetched_at) AS fetched "
                    "FROM weather_forecasts WHERE area_id = %s",
                    (area["id"],),
                )
                cached = cursor.fetchone()
    finally:
        conn.close()

    # A JSON column comes back from the driver as text, so it is parsed here.
    periods = cached["periods"]
    if isinstance(periods, (bytes, bytearray)):
        periods = periods.decode("utf-8")
    if isinstance(periods, str):
        periods = json.loads(periods)

    # fetched_at is shown in Georgia time, as "9:42 AM, Dec 01".
    fetched = datetime.fromtimestamp(int(cached["fetched"]), GEORGIA_TIME)
    as_of = fetched.strftime("%I:%M %p, %b %d").lstrip("0")

    # The next six periods, then the coming weekend's periods that are not
    # already among them, so the weekend is on the page whatever the day (#60).
    shown = periods[:PERIODS_SHOWN]
    shown += [period for period in _weekend_periods(periods) if period not in shown]

    return {
        "periods": shown,
        "as_of": as_of,
        "stale": stale,
        # All of the periods, not just the six shown, so Saturday is in reach.
        "weekend_rain": _weekend_rain(periods),
    }


# --- River conditions (Core C6) -----------------------------------------------
#
# area_river(area) finds the nearest USGS stream gauge that measures flow, and
# its last 7 days of hourly readings. Two cache tables:
#
#   river_gauges    every flow gauge found so far, with its location. There is
#                   no key to areas: the nearest gauge is a question about
#                   distance, so MySQL answers it with ST_Distance_Sphere.
#   river_readings  one row per gauge per hour: flow and gage height.
#
# Finding gauges: USGS's monitoring-locations lists every kind of station, and
# most near here do not measure flow. So time-series-metadata is asked which
# stations in the box have a flow series (00060) that reported in the last 30
# days, and monitoring-locations only gives their names.

USGS_API = "https://api.waterdata.usgs.gov/ogcapi/v0/collections"
GAUGE_RADIUS_MILES = 15
METERS_PER_MILE = 1609.344
FLOW = "00060"           # USGS parameter: discharge, ft³/s
GAGE_HEIGHT = "00065"    # USGS parameter: gage height, ft
INSTANTANEOUS = "00011"  # USGS statistic: the 15-minute readings themselves


def _gauge_search_box(lat, lng):
    """A box reaching 15 miles from the point each way, as USGS wants it:
    min longitude, min latitude, max longitude, max latitude. A degree of
    latitude is about 69 miles; a degree of longitude shrinks with cos(lat)."""
    dlat = GAUGE_RADIUS_MILES / 69.0
    dlng = GAUGE_RADIUS_MILES / (69.0 * math.cos(math.radians(lat)))
    return f"{lng - dlng:.4f},{lat - dlat:.4f},{lng + dlng:.4f},{lat + dlat:.4f}"


def _fetch_gauges_from_usgs(lat, lng):
    """Flow gauges in the box around a point: [(usgs_id, name, geometry), ...]."""
    series = _get_json(
        f"{USGS_API}/time-series-metadata/items?f=json"
        f"&bbox={_gauge_search_box(lat, lng)}"
        f"&parameter_code={FLOW}&statistic_id={INSTANTANEOUS}&limit=100"
    )["features"]

    # Only gauges still reporting: "end" is the time of a series' last reading.
    recent = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    locations = {}
    for feature in series:
        props = feature["properties"]
        if (props.get("end") or "") >= recent and feature.get("geometry"):
            locations[props["monitoring_location_id"]] = feature["geometry"]
    if not locations:
        return []

    names = _get_json(
        f"{USGS_API}/monitoring-locations/items?f=json"
        f"&id={','.join(locations)}&limit=100"
    )["features"]
    name_by_id = {f["id"]: f["properties"]["monitoring_location_name"] for f in names}
    return [
        (usgs_id, name_by_id.get(usgs_id, usgs_id), geometry)
        for usgs_id, geometry in locations.items()
    ]


def _fetch_readings_from_usgs(usgs_id):
    """The last 7 days of flow and gage height, one reading per hour.

    Returns {reading_time (UTC): {"flow": ..., "gage": ...}}. USGS reads every
    15 minutes; only the on-the-hour readings are kept, as the issue asks.
    """
    features = _get_json(
        f"{USGS_API}/continuous/items?f=json&monitoring_location_id={usgs_id}"
        f"&parameter_code={FLOW},{GAGE_HEIGHT}&time=P7D&limit=10000"
    )["features"]

    hourly = {}
    for feature in features:
        props = feature["properties"]
        when = datetime.fromisoformat(props["time"]).astimezone(timezone.utc)
        if when.minute != 0:
            continue
        column = "flow" if props["parameter_code"] == FLOW else "gage"
        value = float(props["value"]) if props["value"] not in (None, "") else None
        hourly.setdefault(when.replace(tzinfo=None), {"flow": None, "gage": None})[column] = value
    return hourly


def _nearest_gauge(cursor, area_id):
    """The nearest cached gauge within 15 miles of the area's centre, or None."""
    cursor.execute(
        "SELECT g.id, g.usgs_id, g.name, "
        "ST_Distance_Sphere(g.location, a.centroid) / %s AS miles "
        "FROM river_gauges g JOIN areas a ON a.id = %s "
        "WHERE ST_Distance_Sphere(g.location, a.centroid) <= %s "
        "ORDER BY miles LIMIT 1",
        (METERS_PER_MILE, area_id, GAUGE_RADIUS_MILES * METERS_PER_MILE),
    )
    return cursor.fetchone()


@conditions_bp.app_template_global()
def area_river(area):
    """The river panel's data for one area. "status" says which panel to show:

      "ok"           a gauge and its readings ("stale" is True if USGS did not
                     answer and these are the last saved readings)
      "none"         no flow gauge within 15 miles
      "unavailable"  USGS did not answer and nothing is cached
    """
    usgs_errors = (OSError, ValueError, KeyError, TypeError)  # as in area_forecast
    stale = False

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)

        # 1. The nearest gauge we already know about.
        gauge = _nearest_gauge(cursor, area["id"])
        if gauge is None:
            # 2. None cached nearby: ask USGS for the gauges around this area,
            # save them, and look again. (An area with truly no gauge asks
            # again on each visit; the 5-second timeout caps what that costs.)
            try:
                found = _fetch_gauges_from_usgs(area["lat"], area["lng"])
            except usgs_errors as error:
                current_app.logger.warning("USGS gauges failed for area %s: %s", area["id"], error)
                return {"status": "unavailable"}
            for usgs_id, name, geometry in found:
                # GeoJSON is longitude-first, and ST_GeomFromGeoJSON reads it
                # that way (the axis-order rule at the top of schema.sql).
                cursor.execute(
                    "INSERT INTO river_gauges (usgs_id, name, location) "
                    "VALUES (%s, %s, ST_GeomFromGeoJSON(%s)) "
                    "ON DUPLICATE KEY UPDATE name = VALUES(name)",
                    (usgs_id, name, json.dumps(geometry)),
                )
            conn.commit()
            gauge = _nearest_gauge(cursor, area["id"])
            if gauge is None:
                return {"status": "none"}

        # 3. Its readings: fetched within the hour? NULL if there are none yet.
        cursor.execute(
            "SELECT MAX(fetched_at) > NOW() - INTERVAL 1 HOUR AS fresh "
            "FROM river_readings WHERE gauge_id = %s",
            (gauge["id"],),
        )
        if not cursor.fetchone()["fresh"]:
            try:
                hourly = _fetch_readings_from_usgs(gauge["usgs_id"])
            except usgs_errors as error:
                current_app.logger.warning("USGS readings failed for %s: %s", gauge["usgs_id"], error)
                stale = True  # fall through and show what is saved
            else:
                # One row per gauge per hour (the UNIQUE key), so a re-fetch
                # updates rows instead of adding them. fetched_at is set by
                # hand for the same reason as in area_forecast.
                cursor.executemany(
                    "INSERT INTO river_readings (gauge_id, reading_time, flow_cfs, gage_ft) "
                    "VALUES (%s, %s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE flow_cfs = VALUES(flow_cfs), "
                    "gage_ft = VALUES(gage_ft), fetched_at = CURRENT_TIMESTAMP",
                    [(gauge["id"], when, v["flow"], v["gage"]) for when, v in hourly.items()],
                )
                # Keep the table small: nothing older than 8 days.
                cursor.execute(
                    "DELETE FROM river_readings "
                    "WHERE gauge_id = %s AND reading_time < UTC_TIMESTAMP() - INTERVAL 8 DAY",
                    (gauge["id"],),
                )
                conn.commit()

        # 4. Read the last 7 days back, oldest first, for the numbers and chart.
        cursor.execute(
            "SELECT reading_time, flow_cfs, gage_ft FROM river_readings "
            "WHERE gauge_id = %s AND reading_time >= UTC_TIMESTAMP() - INTERVAL 7 DAY "
            "ORDER BY reading_time",
            (gauge["id"],),
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    if not rows:
        return {"status": "unavailable"}
    return _river_panel(gauge, rows, stale)


def _river_panel(gauge, rows, stale):
    """Turn the gauge and its readings into what _conditions.html shows."""

    def georgia_time(utc):
        # reading_time is stored in UTC, as USGS reports it.
        return utc.replace(tzinfo=timezone.utc).astimezone(GEORGIA_TIME)

    latest = rows[-1]
    flows = [r for r in rows if r["flow_cfs"] is not None]

    summary = ""
    median_flow = None
    if flows:
        # N1: is the river lower than usual for this week?
        median_flow = statistics.median(float(r["flow_cfs"]) for r in flows)
        first, last = float(flows[0]["flow_cfs"]), float(flows[-1]["flow_cfs"])
        if last > first * 1.1:
            trend = "rising"
        elif last < first * 0.9:
            trend = "falling"
        else:
            trend = "about steady"
        summary = (
            f"Flow went from {first:,.0f} to {last:,.0f} cubic feet per second "
            f"over the last 7 days: {trend}."
        )

    return {
        "status": "ok",
        "stale": stale,
        "gauge_name": gauge["name"],
        "miles": round(float(gauge["miles"]), 1),
        "flow": float(latest["flow_cfs"]) if latest["flow_cfs"] is not None else None,
        "gage": float(latest["gage_ft"]) if latest["gage_ft"] is not None else None,
        "as_of": georgia_time(latest["reading_time"]).strftime("%I:%M %p, %b %d").lstrip("0"),
        # "Tue 2 PM": the hour without a leading zero.
        "chart_labels": [
            f"{t:%a} {t.hour % 12 or 12} {t:%p}"
            for t in (georgia_time(r["reading_time"]) for r in flows)
        ],
        "chart_flows": [float(r["flow_cfs"]) for r in flows],
        "summary": summary,
        "median_flow": median_flow,
        "below_median": float(flows[-1]["flow_cfs"]) < median_flow if flows else None,
    }
