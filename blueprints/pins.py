"""Personal pins (Nice-to-have N8): a member's own spots on the map.

A pin is one exact spot - anywhere, not tied to an area - with the member's
description ("4 bass at the bend below the dam"). Pins are private: only the
member who dropped them ever sees them.

The routes are the four parts of CRUD, all on one page, like My areas:

    POST /my-pins/add               Create: a spot clicked on the map, with a description
    GET  /my-pins                   Read:   this member's pins, on a map and in a list
    POST /my-pins/<id>/edit         Update: change a pin's description
    POST /my-pins/<id>/delete       Delete: remove a pin

Every route needs a signed-in member (login_required), and every query has
WHERE user_id = %s, so member A can never see or change member B's pins.

Spatial SQL follows the axis-order rules at the top of schema.sql: a point
goes in as GeoJSON (longitude first) through ST_GeomFromGeoJSON, and comes out
through ST_Latitude / ST_Longitude. Never hand-written WKT.
"""

import json

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from blueprints.auth import login_required
from database import get_connection

pins_bp = Blueprint("pins", __name__)

MAX_DESCRIPTION_LENGTH = 1000


def _description_from_form():
    """The description, trimmed, or None after flashing what was wrong."""
    description = request.form.get("description", "").strip()
    if not description:
        flash("Write something about this spot.", "danger")
        return None
    if len(description) > MAX_DESCRIPTION_LENGTH:
        flash(f"Descriptions can be at most {MAX_DESCRIPTION_LENGTH} characters.", "danger")
        return None
    return description


def _own_pin(cursor, pin_id):
    """404 unless this pin is the signed-in member's. Someone else's pin and
    a pin that does not exist look the same, so neither is revealed."""
    cursor.execute(
        "SELECT id FROM pins WHERE id = %s AND user_id = %s",
        (pin_id, session["user_id"]),
    )
    if cursor.fetchone() is None:
        abort(404)


@pins_bp.route("/my-pins")
@login_required
def my_pins():
    """Read: this member's pins, newest first, for the map and the list."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, ST_Latitude(location) AS lat, ST_Longitude(location) AS lng, "
            "description, created_at "
            "FROM pins WHERE user_id = %s "
            "ORDER BY created_at DESC, id DESC",
            (session["user_id"],),
        )
        pins = cursor.fetchall()
    finally:
        conn.close()

    # The same pins as plain values for the map's JavaScript (dates and
    # decimals are not JSON, so they are turned into text and floats here).
    map_pins = [
        {
            "lat": float(pin["lat"]),
            "lng": float(pin["lng"]),
            "description": pin["description"],
            "date": pin["created_at"].strftime("%b %d, %Y"),
        }
        for pin in pins
    ]
    return render_template(
        "my_pins.html",
        pins=pins,
        map_pins=map_pins,
        max_description_length=MAX_DESCRIPTION_LENGTH,
    )


@pins_bp.route("/my-pins/add", methods=["POST"])
@login_required
def add_pin():
    """Create: the spot the member clicked on the map, with their description."""
    lat = request.form.get("lat", type=float)
    lng = request.form.get("lng", type=float)
    if lat is None or lng is None or not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
        flash("Click a spot on the map first.", "danger")
        return redirect(url_for("pins.my_pins"))
    description = _description_from_form()
    if description is None:
        return redirect(url_for("pins.my_pins"))

    # GeoJSON is longitude first; ST_GeomFromGeoJSON reads it that way and
    # gives SRID 4326, the column's SRID.
    point = json.dumps({"type": "Point", "coordinates": [round(lng, 6), round(lat, 6)]})
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO pins (user_id, location, description) "
            "VALUES (%s, ST_GeomFromGeoJSON(%s), %s)",
            (session["user_id"], point, description),
        )
        conn.commit()
    finally:
        conn.close()

    flash("Pin saved.", "success")
    return redirect(url_for("pins.my_pins"))


@pins_bp.route("/my-pins/<int:pin_id>/edit", methods=["POST"])
@login_required
def edit_pin(pin_id):
    """Update: change one of this member's pin descriptions."""
    description = _description_from_form()
    if description is None:
        return redirect(url_for("pins.my_pins"))

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        _own_pin(cursor, pin_id)
        cursor.execute(
            "UPDATE pins SET description = %s WHERE id = %s AND user_id = %s",
            (description, pin_id, session["user_id"]),
        )
        conn.commit()
    finally:
        conn.close()

    flash("Pin updated.", "success")
    return redirect(url_for("pins.my_pins"))


@pins_bp.route("/my-pins/<int:pin_id>/delete", methods=["POST"])
@login_required
def delete_pin(pin_id):
    """Delete: remove one of this member's pins."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        _own_pin(cursor, pin_id)
        cursor.execute(
            "DELETE FROM pins WHERE id = %s AND user_id = %s",
            (pin_id, session["user_id"]),
        )
        conn.commit()
    finally:
        conn.close()

    flash("Pin deleted.", "success")
    return redirect(url_for("pins.my_pins"))
