import os
import secrets
import sqlite3
import time
from uuid import uuid4

import requests
from flagsmith import Flagsmith
from flagsmith.exceptions import FlagsmithClientError
from flask import Flask, abort, g, redirect, render_template, request, session

from editor import KEYS, LABELS, SAMPLE, formulas, initialize, save_first


def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ["SESSION_SECRET"]
    app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True)
    base = os.environ["FLAGSMITH_BASE"].rstrip("/") + "/api/v1/"
    key = os.environ["FLAGSMITH_ENVIRONMENT_KEY"]
    sdk = Flagsmith(environment_key=key, api_url=base)
    path = os.environ.get("REVIEW_DB", "preview.sqlite")
    with sqlite3.connect(path) as setup:
        initialize(setup)

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(path, timeout=30)
        return g.db

    @app.teardown_appcontext
    def close(error):
        if "db" in g:
            g.db.close()

    def ingest(event):
        response = requests.post(base + "events", headers={"X-Environment-Key":key},
                                 json={"events":[event]}, timeout=5)
        response.raise_for_status()

    def drain():
        # Persist original event time. Repeating an acknowledged occurrence after a
        # lost response is safe because Flagsmith counts distinct identities.
        for who, task, event, stamp in db().execute(
                "SELECT id,task,event,stamp FROM saves WHERE sent=0 ORDER BY stamp LIMIT 100").fetchall():
            ingest(dict(event=event, identifier=who, timestamp=stamp))
            with db():
                db().execute("UPDATE saves SET sent=1 WHERE id=? AND task=?", (who, task))

    @app.cli.command("retry-events")
    def retry_events():
        while db().execute("SELECT 1 FROM saves WHERE sent=0 LIMIT 1").fetchone():
            drain()

    @app.before_request
    def retry():
        if request.endpoint in ("review","save"):
            try:
                drain()
            except requests.RequestException:
                app.logger.warning("Event delivery pending")

    @app.after_request
    def private(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def review():
        if "id" not in session:
            session.permanent = True
            session["id"], session["csrf"] = uuid4().hex, secrets.token_urlsafe()
            return redirect("/")
        who = session["id"]
        row = db().execute("SELECT arm FROM participants WHERE id=?", (who,)).fetchone()
        if row is None:
            try:
                flag = sdk.get_identity_flags(who).get_flag("metric_preview")
                if not (flag.enabled and flag.experiment and flag.experiment.in_experiment
                        and flag.variant and flag.value in ("A","B")):
                    abort(503)
                ingest(dict(event="$flag_exposure", identifier=who, feature_name="metric_preview",
                            value=flag.variant, metadata={"experiment_id":flag.experiment.id},
                            timestamp=time.time_ns()//1_000_000))
            except (requests.RequestException, FlagsmithClientError) as exc:
                app.logger.warning("Assignment unavailable: %s", type(exc).__name__)
                abort(503)
            with db():
                db().execute("INSERT OR IGNORE INTO participants VALUES(?,?)", (who, flag.value))
            row = db().execute("SELECT arm FROM participants WHERE id=?", (who,)).fetchone()
        task = 1 + db().execute("SELECT count(*) FROM saves WHERE id=?", (who,)).fetchone()[0]
        baskets = [orders for _, orders in SAMPLE]
        values = formulas(baskets)
        revenue = sum(sum(basket) for basket in baskets)
        subtotal = " + ".join(f"${sum(b)/len(b):g}" if b else "$0" for b in baskets)
        workings = (f"${revenue} ÷ {sum(map(len,baskets))} orders",
                    f"({subtotal}) ÷ {len(baskets)} shoppers",
                    f"${revenue} ÷ {len(baskets)} shoppers")
        return render_template("editor.html", task=task, preview=row[0]=="B", sample=SAMPLE,
                               options=list(zip(KEYS,LABELS,values,workings)))

    @app.post("/save")
    def save():
        if not session.get("id") or request.form.get("csrf") != session["csrf"]:
            abort(403)
        try:
            save_first(db(), session["id"], int(request.form.get("task","")), request.form.get("formula"))
        except ValueError:
            abort(400)
        return redirect("/", code=303)

    return app
