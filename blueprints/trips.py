"""The trip log (Nice-to-have N2): a member's dated trips to an area.

One row in trips is one trip: the day, the one activity (hunting, fishing or
hiking) and the member's notes ("caught 4 bass below the dam"). Unlike a
saved area, a member can log many trips to the same area.

The routes are the four parts of CRUD:

    POST /trips/add                 Create: log a trip from the area page
    (area page, trip_log(area))     Read:   this member's trips to this area
    GET  /trips/<id>/edit           Update: the edit form ...
    POST /trips/<id>/edit                   ... and saving it
    POST /trips/<id>/delete         Delete: remove one trip

Every route needs a signed-in member (login_required), and every query has
WHERE user_id = %s, so member A can never see or change member B's trips,
whatever id they put in the URL.

The form and the history are on the area page, in templates/_conditions.html,
which calls trip_log(area) below - the same pattern as saved_area().
"""

from datetime import date, datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from mysql.connector import IntegrityError

from blueprints.auth import login_required
from blueprints.conditions import GEORGIA_TIME  # one definition of "Georgia time" for the app
from database import get_connection

trips_bp = Blueprint("trips", __name__)

MAX_NOTE_LENGTH = 1000  # trips.note is VARCHAR(1000)
EARLIEST_TRIP = date(1950, 1, 1)
NO_SUCH_ROW = 1452  # MySQL: a foreign key pointed at an area or activity that does not exist


def _activities(cursor):
    """Hunting, fishing, hiking: the choices for the activity drop-down."""
    cursor.execute("SELECT id, name FROM activities ORDER BY id")
    return cursor.fetchall()


def _trip_from_form():
    """Check the form. Returns (activity_id, trip_date, note), or None after
    flashing what was wrong. The browser checks these too, but anyone can
    send a request without the browser, so the server checks every one."""
    activity_id = request.form.get("activity_id", type=int)
    note = request.form.get("note", "").strip()
    try:
        trip_date = date.fromisoformat(request.form.get("trip_date", ""))
    except ValueError:
        trip_date = None

    # "Today" in Georgia, not on the server's clock, which may be UTC.
    today = datetime.now(GEORGIA_TIME).date()

    if activity_id is None:
        flash("Choose what you did on the trip.", "danger")
    elif trip_date is None:
        flash("Enter the date of the trip.", "danger")
    elif trip_date > today:
        # The database cannot check this: MySQL does not allow CURDATE() in a CHECK.
        flash("A trip date cannot be in the future.", "danger")
    elif trip_date < EARLIEST_TRIP:
        flash("That date is too far back.", "danger")
    elif len(note) > MAX_NOTE_LENGTH:
        flash(f"Notes can be at most {MAX_NOTE_LENGTH} characters.", "danger")
    else:
        return activity_id, trip_date, note
    return None


def _own_trip_area(cursor, trip_id):
    """The area_id of this member's trip, or a 404 if it is not theirs.
    Someone else's trip and a trip that does not exist look the same."""
    cursor.execute(
        "SELECT area_id FROM trips WHERE id = %s AND user_id = %s",
        (trip_id, session["user_id"]),
    )
    row = cursor.fetchone()
    if row is None:
        abort(404)
    return row["area_id"]


@trips_bp.app_template_global()
def trip_log(area):
    """Read: the signed-in member's trips to this area, newest first, and the
    activity choices for the form. None for a visitor who is not signed in."""
    if "user_id" not in session:
        return None
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        # The JOIN gives each trip its activity's name ("Fishing").
        cursor.execute(
            "SELECT t.id, t.trip_date, t.note, ac.name AS activity, ac.slug "
            "FROM trips t JOIN activities ac ON ac.id = t.activity_id "
            "WHERE t.user_id = %s AND t.area_id = %s "
            "ORDER BY t.trip_date DESC, t.id DESC",
            (session["user_id"], area["id"]),
        )
        trips = cursor.fetchall()
        activities = _activities(cursor)
    finally:
        conn.close()
    return {
        "trips": trips,
        "activities": activities,
        "today": datetime.now(GEORGIA_TIME).date().isoformat(),
        "max_note_length": MAX_NOTE_LENGTH,
    }


@trips_bp.route("/trips/add", methods=["POST"])
@login_required
def add_trip():
    """Create: log a trip to the area whose page the form is on."""
    area_id = request.form.get("area_id", type=int)
    if area_id is None:
        abort(400)
    trip = _trip_from_form()
    if trip is None:
        return redirect(url_for("areas.area_page", area_id=area_id))
    activity_id, trip_date, note = trip

    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO trips (user_id, area_id, activity_id, trip_date, note) "
                "VALUES (%s, %s, %s, %s, %s)",
                (session["user_id"], area_id, activity_id, trip_date, note),
            )
            conn.commit()
        except IntegrityError as error:
            if error.errno == NO_SUCH_ROW:
                abort(404)  # an area or activity id that does not exist
            raise
    finally:
        conn.close()

    flash("Trip logged.", "success")
    return redirect(url_for("areas.area_page", area_id=area_id))


@trips_bp.route("/trips/<int:trip_id>/edit", methods=["GET", "POST"])
@login_required
def edit_trip(trip_id):
    """Update: GET shows the form filled in; POST saves it."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        area_id = _own_trip_area(cursor, trip_id)

        if request.method == "POST":
            trip = _trip_from_form()
            if trip is None:
                return redirect(url_for("trips.edit_trip", trip_id=trip_id))
            activity_id, trip_date, note = trip
            try:
                cursor.execute(
                    "UPDATE trips SET activity_id = %s, trip_date = %s, note = %s "
                    "WHERE id = %s AND user_id = %s",
                    (activity_id, trip_date, note, trip_id, session["user_id"]),
                )
                conn.commit()
            except IntegrityError as error:
                if error.errno == NO_SUCH_ROW:
                    abort(404)
                raise
            flash("Trip updated.", "success")
            return redirect(url_for("areas.area_page", area_id=area_id))

        cursor.execute(
            "SELECT t.id, t.activity_id, t.trip_date, t.note, a.name AS area_name "
            "FROM trips t JOIN areas a ON a.id = t.area_id "
            "WHERE t.id = %s AND t.user_id = %s",
            (trip_id, session["user_id"]),
        )
        trip = cursor.fetchone()
        activities = _activities(cursor)
    finally:
        conn.close()

    return render_template(
        "trip_edit.html",
        trip=trip,
        area_id=area_id,
        activities=activities,
        today=datetime.now(GEORGIA_TIME).date().isoformat(),
        max_note_length=MAX_NOTE_LENGTH,
    )


@trips_bp.route("/trips/<int:trip_id>/delete", methods=["POST"])
@login_required
def delete_trip(trip_id):
    """Delete: remove one of this member's trips."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        area_id = _own_trip_area(cursor, trip_id)
        cursor.execute(
            "DELETE FROM trips WHERE id = %s AND user_id = %s",
            (trip_id, session["user_id"]),
        )
        conn.commit()
    finally:
        conn.close()

    flash("Trip deleted.", "success")
    return redirect(url_for("areas.area_page", area_id=area_id))
