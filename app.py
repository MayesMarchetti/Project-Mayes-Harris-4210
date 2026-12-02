"""The Flask application.

Run it locally with:

    python app.py          ->  http://127.0.0.1:5000

On the class server this file is not what runs. Dokku reads the Procfile and
starts gunicorn against the same `app` object defined below, so whatever works
here works there.
"""

import os
import secrets

from dotenv import load_dotenv
from flask import Flask, render_template

from database import DatabaseNotConfigured, is_configured

load_dotenv()

app = Flask(__name__)

# A missing secret key is a warning, not a crash. Module 3 has no logins and no
# sessions, so refusing to start without one would block the app for two weeks
# for no reason. Set FLASK_SECRET_KEY once you do have logins - a key generated
# at startup is a different key after every restart, which logs everyone out.
_configured_key = os.getenv("FLASK_SECRET_KEY")
app.secret_key = _configured_key or secrets.token_hex(32)
if not _configured_key:
    app.logger.warning(
        "FLASK_SECRET_KEY is not set - using a throwaway key generated at "
        "startup. Sessions will not survive a restart."
    )

# The login cookie (Core C4). Flask already makes it HttpOnly, so JavaScript on
# the page can never read it. Secure means the browser only sends it over
# https, which the live site uses. SameSite=Lax means another website cannot
# make your browser send it along with a form POST, so a stranger's page cannot
# submit forms here as you.
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Does a database connection string exist? Nothing connects here; this only
# asks. The Examples page uses it to explain itself when there is no database.
app.config["DATABASE_CONFIGURED"] = is_configured()


@app.route("/")
def index():
    # The map page. Its data comes from the /api/... routes in blueprints/areas.py,
    # which the JavaScript in static/js/app.js calls after the page loads.
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/healthz")
def healthz():
    """Something cheap to visit to prove the app is actually up.

    Also answers "did the running app actually pick up DATABASE_URL?" -
    config:show lists what is set, but only this proves the app read it.
    """
    return {"status": "ok", "database": app.config["DATABASE_CONFIGURED"]}, 200


# --- Blueprints -------------------------------------------------------------
# A blueprint is a group of related pages kept in its own file. Register each
# one here. You will add your own in Module 4 and remove the examples one.
from blueprints.areas import areas_bp  # noqa: E402
from blueprints.auth import auth_bp  # noqa: E402
from blueprints.conditions import conditions_bp  # noqa: E402
from blueprints.examples import examples_bp  # noqa: E402
from blueprints.saved import saved_bp  # noqa: E402
from blueprints.trips import trips_bp  # noqa: E402

app.register_blueprint(areas_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(conditions_bp)
app.register_blueprint(examples_bp)
app.register_blueprint(saved_bp)
app.register_blueprint(trips_bp)


# --- Error pages ------------------------------------------------------------
@app.errorhandler(DatabaseNotConfigured)
def database_not_configured(error):
    """Shown when a page needs a database and none is set up yet.

    This is why no page in blueprints/ has to check whether a database exists:
    they just use it, and if it is not there this handler explains why. Every
    blueprint you write later gets the same behaviour for free.
    """
    return render_template("no_database.html", message=str(error)), 503


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(error):
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
