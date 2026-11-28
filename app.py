"""Two review decisions under one Flagsmith assignment."""
import atexit
import json
import os
import sqlite3
from pathlib import Path
from uuid import uuid4

from flask import Flask, abort, g, redirect, render_template, request, session
from flagsmith import EventProcessorConfig, Flagsmith

CASES = json.loads(Path(__file__).with_name("cases.json").read_text())
CHOICES = {"ship": "Ship variant", "keep": "Keep control", "wait": "Wait"}


def create_app(client=None, database=None):
    app = Flask(__name__)
    app.secret_key = os.environ["SESSION_SECRET"]
    app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True)
    path = database or os.environ.get("REVIEW_DB", "reviews.sqlite")
    if client is None:
        base = os.environ["FLAGSMITH_BASE"].rstrip("/")
        client = Flagsmith(
            environment_key=os.environ["FLAGSMITH_ENVIRONMENT_KEY"],
            api_url=base + "/api/v1/", enable_events=True,
            event_processor_config=EventProcessorConfig(events_api_url=base + "/api/"),
        )
        atexit.register(client.close)

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(path, timeout=20)
        return g.db

    with app.app_context():
        db().executescript("""
            CREATE TABLE IF NOT EXISTS reviewers (id TEXT PRIMARY KEY, arm TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS decisions (id TEXT, scenario TEXT, choice TEXT,
                PRIMARY KEY (id, scenario));
        """)
        g.pop('db').close()

    @app.teardown_appcontext
    def close(error):
        if "db" in g:
            g.db.close()

    @app.get("/")
    def review():
        if "id" not in session:
            session.permanent = True
            session["id"] = str(uuid4())
            session["token"] = uuid4().hex
            return redirect("/")
        identity = session["id"]
        try:
            flag = client.get_experiment_flag("review_copy", identifier=identity)
        except Exception:
            app.logger.exception("Assignment unavailable")
            abort(503)
        if not (flag.enabled and flag.experiment and flag.experiment.in_experiment
                and flag.variant is not None and flag.value in ("A", "B")):
            abort(503)
        with db():
            db().execute("INSERT OR IGNORE INTO reviewers VALUES (?, ?)", (identity, flag.value))
        arm, = db().execute("SELECT arm FROM reviewers WHERE id=?", (identity,)).fetchone()
        if arm != flag.value:
            abort(409)
        answers = dict(db().execute("SELECT scenario, choice FROM decisions WHERE id=?", (identity,)))
        case = next((c for c in CASES if c["id"] not in answers), None)
        return render_template("review.html", case=case, arm=arm, choices=CHOICES, answers=answers)

    @app.post("/decision")
    def decide():
        key, choice = request.form.get("case"), request.form.get("choice")
        if not session.get("id") or request.form.get("token") != session["token"]:
            abort(403)
        if key not in [c["id"] for c in CASES] or choice not in CHOICES:
            abort(400)
        identity = session["id"]
        with db():
            db().execute("BEGIN IMMEDIATE")
            if not db().execute("SELECT 1 FROM reviewers WHERE id=?", (identity,)).fetchone():
                abort(409)
            if key == "conclusive" and not db().execute(
                "SELECT 1 FROM decisions WHERE id=? AND scenario='inconclusive'", (identity,)
            ).fetchone():
                abort(409)
            added = db().execute("INSERT OR IGNORE INTO decisions VALUES (?, ?, ?)", (identity, key, choice))
            if added.rowcount:
                client.track_event(f"{key}_{choice}", identifier=identity)
        return redirect("/", code=303)

    @app.errorhandler(503)
    def unavailable(error):
        return "Review unavailable. Check the Flagsmith connection and running review_copy experiment.", 503

    return app
