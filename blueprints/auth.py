"""Accounts (Core C4): register, log in, log out.

Written by Harris Whiddon and Mayes Marchetti together: Harris built the first
version (register, log in, log out, Remember me); Mayes added confirm password,
the members-only /account page, login_required and the cookie settings.

How a login works here, in three pieces:

  1. Passwords are never stored. generate_password_hash() turns the password
     into a salted scrypt hash, and that hash is what goes in users.password_hash.
     check_password_hash() later answers "does this password match that hash?"
     Both come from werkzeug, which is installed with Flask.

  2. Who is signed in is kept in Flask's `session` - a cookie the browser sends
     back on every request, signed with FLASK_SECRET_KEY so nobody can edit it.
     We store two things in it: the member's user_id and their email. The
     cookie settings (HttpOnly, Secure, SameSite) are in app.py.

     "Remember me": a normal session cookie lasts through every refresh and
     click, but is deleted when the browser closes. Setting session.permanent =
     True gives the cookie an expiry date instead (Flask's default is 31 days),
     so the member is still signed in when they come back. Log out clears it
     either way.

  3. login_required (below) goes on any route only members may see. Every
     other page - the map, search, area pages - stays open to visitors.
     Other blueprints import it: `from blueprints.auth import login_required`.
"""

from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from mysql.connector import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_connection

auth_bp = Blueprint("auth", __name__)

MIN_PASSWORD_LENGTH = 8


def login_required(view):
    """Send anyone who is not signed in to the login page instead."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to see that page.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def _sign_in(user_id, email):
    # clear() first, so nothing from before the login carries over into it.
    session.clear()
    session["user_id"] = user_id
    session["email"] = email
    session.permanent = bool(request.form.get("remember"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("auth/register.html")

    # The browser checks these too, but anyone can skip the browser and send a
    # request straight to this URL, so the server checks every one again.
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm = request.form.get("confirm_password", "")

    error = None
    if not email or "@" not in email or "." not in email.split("@")[-1] or len(email) > 255:
        error = "Enter a valid email address."
    elif len(password) < MIN_PASSWORD_LENGTH:
        error = f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    elif password != confirm:
        error = "The two passwords do not match."

    if error:
        flash(error, "danger")
        # Send the email back so they do not have to retype it. Never the password.
        return render_template("auth/register.html", email=email), 400

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            # Store a hash of the password, never the password itself.
            cursor.execute(
                "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
                (email, generate_password_hash(password)),
            )
            conn.commit()
        except IntegrityError:
            # One account per email: the UNIQUE key on users.email refused a
            # second row. The database is the one check that two people
            # registering at the same moment cannot slip past.
            flash("An account with that email already exists. Log in instead.", "danger")
            return render_template("auth/register.html", email=email), 400
        user_id = cursor.lastrowid
    finally:
        conn.close()

    # Signed in straight away after registering.
    _sign_in(user_id, email)
    flash(f"Welcome! Signed in as {email}.", "success")
    return redirect(url_for("index"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("auth/login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, email, password_hash FROM users WHERE email = %s", (email,)
        )
        user = cursor.fetchone()
    finally:
        conn.close()

    # Same message whether the email or the password was wrong, so the page
    # never reveals which emails have accounts.
    if user is None or not check_password_hash(user["password_hash"], password):
        flash("Email or password is incorrect.", "danger")
        return render_template("auth/login.html", email=email), 401

    _sign_in(user["id"], user["email"])
    flash(f"Signed in as {user['email']}.", "success")
    return redirect(url_for("index"))


@auth_bp.route("/logout", methods=["POST"])
def logout():
    # A POST (a button), not a link, because it changes something - and so
    # another site cannot log you out with an <img src="/logout">.
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("index"))


@auth_bp.route("/account")
@login_required
def account():
    """A members-only page: proof that login_required works."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT email, created_at FROM users WHERE id = %s",
            (session["user_id"],),
        )
        user = cursor.fetchone()
    finally:
        conn.close()

    if user is None:
        # The account was deleted while this person was still signed in.
        session.clear()
        return redirect(url_for("auth.login"))
    return render_template("auth/account.html", user=user)
