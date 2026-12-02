"""Saved areas with notes (Core C7).

saved_areas is the junction between users and areas: one row says "this
member saved this area", with the member's own note. Its primary key is
(user_id, area_id), so the database itself refuses a second save of the same
area by the same member.

The four routes are the four parts of CRUD:

    POST /my-areas/save                 Create: save an area, with a note
    GET  /my-areas                      Read:   the member's saved areas
    POST /my-areas/<area_id>/note       Update: change the note
    POST /my-areas/<area_id>/remove     Delete: take the area off the list

Every one needs a signed-in member (login_required), and every query has
WHERE user_id = %s with the signed-in member's id, so member A can never see
or change member B's list, whatever they type into the URL or the form.

The Save button itself is on the area page, in templates/_conditions.html,
which calls saved_area(area) below to know whether to show "Save" or "Saved".
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from mysql.connector import IntegrityError

from blueprints.auth import login_required
from database import get_connection

saved_bp = Blueprint("saved", __name__)

MAX_NOTE_LENGTH = 500  # saved_areas.note is VARCHAR(500)

# MySQL's error numbers for the two ways an INSERT here can be refused.
DUPLICATE_ROW = 1062  # the PRIMARY KEY (user_id, area_id): already saved
NO_SUCH_AREA = 1452   # the FOREIGN KEY to areas: that area id does not exist


def _note_from_form():
    """The note from the form, trimmed, or None if it is too long."""
    note = request.form.get("note", "").strip()
    if len(note) > MAX_NOTE_LENGTH:
        flash(f"Notes can be at most {MAX_NOTE_LENGTH} characters.", "danger")
        return None
    return note


@saved_bp.app_template_global()
def saved_area(area):
    """The signed-in member's save of this area, or None.

    _conditions.html uses it to show "Save" or "Saved". A visitor who is not
    signed in has no saves, so the database is not asked at all.
    """
    if "user_id" not in session:
        return None
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT note, saved_at FROM saved_areas WHERE user_id = %s AND area_id = %s",
            (session["user_id"], area["id"]),
        )
        return cursor.fetchone()
    finally:
        conn.close()


@saved_bp.route("/my-areas")
@login_required
def my_areas():
    """Read: every area this member saved, newest first, with the area's name."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        # The JOIN is the many-to-many at work: saved_areas holds only the two
        # ids and the note; the area's name and county come from areas.
        cursor.execute(
            "SELECT s.area_id, s.note, s.saved_at, a.name, a.county, a.agency "
            "FROM saved_areas s JOIN areas a ON a.id = s.area_id "
            "WHERE s.user_id = %s "
            "ORDER BY s.saved_at DESC",
            (session["user_id"],),
        )
        rows = cursor.fetchall()
    finally:
        conn.close()
    return render_template(
        "my_areas.html", saved=rows, max_note_length=MAX_NOTE_LENGTH
    )


@saved_bp.route("/my-areas/save", methods=["POST"])
@login_required
def save():
    """Create: save the area from the area page's form, with its note."""
    area_id = request.form.get("area_id", type=int)
    if area_id is None:
        abort(400)
    note = _note_from_form()
    if note is None:
        return redirect(url_for("areas.area_page", area_id=area_id))

    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO saved_areas (user_id, area_id, note) VALUES (%s, %s, %s)",
                (session["user_id"], area_id, note),
            )
            conn.commit()
        except IntegrityError as error:
            if error.errno == DUPLICATE_ROW:
                # Pressed twice, or two tabs: the primary key kept it to one row.
                flash("That area is already in My areas.", "info")
                return redirect(url_for("areas.area_page", area_id=area_id))
            if error.errno == NO_SUCH_AREA:
                abort(404)
            raise
    finally:
        conn.close()

    flash("Saved to My areas.", "success")
    return redirect(url_for("areas.area_page", area_id=area_id))


@saved_bp.route("/my-areas/<int:area_id>/note", methods=["POST"])
@login_required
def edit_note(area_id):
    """Update: change the note on one of this member's saved areas."""
    note = _note_from_form()
    if note is None:
        return redirect(url_for("saved.my_areas"))

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE saved_areas SET note = %s WHERE user_id = %s AND area_id = %s",
            (note, session["user_id"], area_id),
        )
        conn.commit()
    finally:
        conn.close()

    flash("Note saved.", "success")
    return redirect(url_for("saved.my_areas"))


@saved_bp.route("/my-areas/<int:area_id>/remove", methods=["POST"])
@login_required
def remove(area_id):
    """Delete: take one area off this member's list. The area itself stays."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM saved_areas WHERE user_id = %s AND area_id = %s",
            (session["user_id"], area_id),
        )
        conn.commit()
    finally:
        conn.close()

    flash("Removed from My areas.", "success")
    return redirect(url_for("saved.my_areas"))
