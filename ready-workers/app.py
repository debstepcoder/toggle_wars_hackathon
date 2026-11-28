import csv
import hashlib
import json
import os
import sqlite3
import threading
import time
from pathlib import Path
from contextlib import closing
from flask import Flask, abort, jsonify, request, render_template
from flagsmith import Flagsmith
import requests
from core import on_time, parse, prepare_queue, schema, store_event, verified
from worker import PROFILES, run


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8192
    path = os.environ.get("READY_DB","ready.sqlite")
    base = os.environ["FLAGSMITH_BASE"].rstrip("/")+"/api/v1/"
    key = os.environ["FLAGSMITH_ENVIRONMENT_KEY"]
    assignment_sdk = Flagsmith(environment_key=key,api_url=base)
    slot = threading.Lock()
    with closing(sqlite3.connect(path)) as db, db:
        schema(db)

    def drain(db):
        for who,name,payload in db.execute("SELECT id,event,payload FROM outbox WHERE sent=0 ORDER BY rowid").fetchall():
            response = requests.post(base+"events",headers={"X-Environment-Key":key},
                json={"events":[json.loads(payload)]},timeout=3)
            response.raise_for_status()
            with db:
                db.execute("UPDATE outbox SET sent=1 WHERE id=? AND event=?", (who,name))

    @app.cli.command("flush")
    def flush():
        with closing(sqlite3.connect(path)) as db:
            drain(db)

    @app.get("/")
    def dashboard():
        return render_template("dashboard.html",sample=Path(__file__).with_name("example.csv").read_text(),
                               native=os.environ.get("FLAGSMITH_UI","http://localhost:8075"))

    @app.get("/ledger")
    def ledger():
        with closing(sqlite3.connect(path)) as db:
            db.row_factory=sqlite3.Row
            rows=db.execute("""SELECT arm,profile,count(*) n,sum(state='correct') correct,
                               avg(latency_ms) ms,sum(attempts) attempts FROM batches
                               GROUP BY profile,arm ORDER BY profile,arm""")
            return jsonify([dict(r) for r in rows])

    @app.get("/health")
    def health():
        return {"status":"ready"}

    def receipt(db,who):
        r = db.execute("SELECT arm,profile,state,output,latency_ms,attempts,transmitted,documents FROM batches WHERE id=?", (who,)).fetchone()
        return jsonify(id=who,arm=r[0],profile=r[1],state=r[2],output=json.loads(r[3]),
                       latency_ms=r[4],remote_attempts=r[5],remote_transmitted=r[6],document_attempts=r[7])

    @app.post("/imports/<uuid:batch_id>")
    def ingest(batch_id):
        start = time.monotonic()
        deadline = start+1
        who = str(batch_id)
        profile = request.args.get("profile","healthy")
        if profile not in PROFILES:
            abort(400)
        try:
            body = request.get_data().decode("utf-8")
            rows = parse(body)
            fifo = prepare_queue(rows)
        except OverflowError:
            abort(429)
        except (UnicodeError,ValueError,csv.Error):
            abort(400)
        digest = hashlib.sha256(body.encode()).hexdigest()
        if not slot.acquire(blocking=False):
            abort(429)
        try:
            with closing(sqlite3.connect(path)) as db:
                prior=db.execute("SELECT digest,profile FROM batches WHERE id=?", (who,)).fetchone()
                if prior:
                    if prior!=(digest,profile):
                        abort(409)
                    # With the single service process and exclusive slot, any remaining
                    # running record here is from an interrupted process.
                    with db:
                        db.execute("UPDATE batches SET state='interrupted' WHERE id=? AND state='running'", (who,))
                    drain(db)
                    return receipt(db,who)
                flag=assignment_sdk.get_identity_flags(who).get_flag("worker_admission")
                if not (flag.enabled and flag.experiment and flag.experiment.in_experiment
                        and flag.variant and flag.value in ("A","B")):
                    abort(503)
                with db:
                    db.execute("INSERT INTO batches(id,digest,profile,arm,state) VALUES(?,?,?,?,?)",
                               (who,digest,profile,flag.value,"running"))
                    store_event(db,who,"$flag_exposure",dict(feature_name="worker_admission",
                                value=flag.variant,metadata={"experiment_id":flag.experiment.id}))
                try:
                    output,attempts,sent,docs=run(fifo,flag.value,profile,os.environ["WORKER_KEY"],base,deadline)
                    with db:
                        db.execute("UPDATE batches SET output=?,attempts=?,transmitted=?,documents=? WHERE id=?",
                                   (json.dumps(output),attempts,sent,docs,who))
                    finish=time.monotonic()
                    correct=verified(rows,output)
                    state="late" if not on_time(finish,deadline) else ("correct" if correct else "incomplete")
                    with db:
                        db.execute("UPDATE batches SET state=?,latency_ms=? WHERE id=?", (state,(finish-start)*1000,who))
                        if state=="correct":
                            store_event(db,who,"batch_correct",{})
                except Exception:
                    with db:
                        db.execute("UPDATE batches SET state='error',latency_ms=? WHERE id=?",((time.monotonic()-start)*1000,who))
                    raise
                drain(db)
                return receipt(db,who)
        finally:
            slot.release()
    return app
