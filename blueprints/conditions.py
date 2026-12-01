"""Conditions on the area page: the weather.gov forecast (Core C5).

The area page (templates/area.html) is Mayes's. Harris's panels go into it
through {% include "_conditions.html" %}, so this file never touches Mayes's
route. Instead it gives the templates one function, area_forecast(area), which
_conditions.html calls to get the forecast for the area on the page.

How area_forecast() decides what to show, in order:

  1. The cache. If weather_forecasts has a row for this area that is less than
     an hour old, use it. No call to weather.gov at all.
  2. weather.gov, two calls:
       /points/{lat},{lon}                 which forecast grid square is this?
       /gridpoints/{office}/{x},{y}/forecast   that square's forecast
     Every call sends a User-Agent (weather.gov refuses requests without one)
     and gives up after 5 seconds.
  3. Save what came back in weather_forecasts, so the next visitor within the
     hour gets it from step 1.

If weather.gov is down, slow or sends something unexpected, it returns None
and the panel says "Forecast unavailable right now". An API is never allowed
to make the page crash.
"""

import json
import urllib.error
import urllib.request
from datetime import datetime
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


def _fetch_from_weather_gov(lat, lng):
    """Ask weather.gov for the forecast at one point. Two calls."""
    # weather.gov wants at most 4 decimal places in the point.
    point = _get_json(f"{WEATHER_API}/points/{lat:.4f},{lng:.4f}")["properties"]
    grid_id, grid_x, grid_y = point["gridId"], point["gridX"], point["gridY"]

    forecast = _get_json(
        f"{WEATHER_API}/gridpoints/{grid_id}/{grid_x},{grid_y}/forecast"
    )["properties"]

    # updateTime looks like "2026-12-01T11:11:40+00:00": weather.gov's own
    # "this forecast was written at" time, stored as UTC without the offset.
    updated = datetime.fromisoformat(forecast["updateTime"]).replace(tzinfo=None)
    return grid_id, grid_x, grid_y, forecast["periods"], updated


@conditions_bp.app_template_global()
def area_forecast(area):
    """The forecast panel's data for one area, or None if there is none.

    Returns {"periods": [...6 periods...], "as_of": "9:42 AM, Dec 01"}.
    app_template_global() is what lets _conditions.html call this by name.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)

        # 1. The cache: this area's forecast, only if fetched in the last hour.
        cursor.execute(
            "SELECT periods, UNIX_TIMESTAMP(fetched_at) AS fetched "
            "FROM weather_forecasts "
            "WHERE area_id = %s AND fetched_at > NOW() - INTERVAL 1 HOUR",
            (area["id"],),
        )
        cached = cursor.fetchone()

        if cached is None:
            # 2. Not cached, or more than an hour old: ask weather.gov.
            try:
                grid_id, grid_x, grid_y, periods, updated = _fetch_from_weather_gov(
                    area["lat"], area["lng"]
                )
            except (OSError, ValueError, KeyError, TypeError) as error:
                # OSError covers no connection, a bad URL, an error status and
                # the 5-second timeout; ValueError, KeyError and TypeError
                # cover a reply that is not the JSON we expected.
                current_app.logger.warning(
                    "weather.gov failed for area %s: %s", area["id"], error
                )
                return None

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

            # Read the row back, so a fresh forecast and a cached one take the
            # same path below.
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

    return {"periods": periods[:PERIODS_SHOWN], "as_of": as_of}
