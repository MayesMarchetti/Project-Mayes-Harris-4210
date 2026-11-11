"""Accounts (Core C4): register, log in, log out.

Who is signed in is kept in Flask's `session` - a cookie the browser sends back
on every request, signed with FLASK_SECRET_KEY so nobody can edit it. We store
two things in it: the member's user_id and their email.

"Remember me": a normal session cookie is deleted when the browser closes.
Setting session.permanent = True gives the cookie an expiry date instead
(Flask's default is 31 days), so the member is still signed in when they come
back. Log out clears it either way.
"""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_connection

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("auth/register.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or len(password) < 8:
        flash("Enter an email and a password of at least 8 characters.", "danger")
        return render_template("auth/register.html", email=email)

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        # One account per email. (The UNIQUE key on users.email also enforces
        # this in the database; checking first lets us show a friendly message.)
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            flash("An account with that email already exists. Log in instead.", "danger")
            return render_template("auth/register.html", email=email)

        # Store a hash of the password, never the password itself.
        cursor.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
            (email, generate_password_hash(password)),
        )
        conn.commit()
        user_id = cursor.lastrowid
    finally:
        conn.close()

    # Signed in straight away after registering.
    session.clear()
    session["user_id"] = user_id
    session["email"] = email
    session.permanent = bool(request.form.get("remember"))
    flash("Welcome! Your account is ready.", "success")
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
        return render_template("auth/login.html", email=email)

    session.clear()
    session["user_id"] = user["id"]
    session["email"] = user["email"]
    session.permanent = bool(request.form.get("remember"))
    flash("Signed in.", "success")
    return redirect(url_for("index"))


@auth_bp.route("/logout", methods=["POST"])
def logout():
    # A POST (a button), not a link, because it changes something.
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("index"))
