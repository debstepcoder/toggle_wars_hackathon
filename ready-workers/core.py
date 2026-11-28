import csv
import io
import json
import queue
import re
import time
from decimal import Decimal


def parse(body):
    reader = csv.reader(io.StringIO(body), strict=True)
    if next(reader, []) != ["id", "usd"]:
        raise ValueError("Expected CSV header id,usd")
    rows, seen = [], set()
    for row in reader:
        if len(row)!=2 or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", row[0]) or row[0] in seen:
            raise ValueError("Invalid or duplicate row ID")
        if not re.fullmatch(r"[0-9]{1,8}\.[0-9]{2}", row[1]):
            raise ValueError("Use nonnegative USD with two decimal places")
        rows.append(row)
        seen.add(row[0])
    if not rows:
        raise ValueError("Empty batch")
    return rows


def convert(row, rule):
    if rule != "cents":
        raise ValueError("Unrecognized import rule")
    return [row[0], int(Decimal(row[1])*100)]


def verified(rows, output):
    # Independent integer oracle: no SDK, Decimal, or worker conversion calls.
    return output == [[key, int(price.replace(".", ""))] for key, price in rows]


def on_time(finished, deadline):
    return finished <= deadline


def prepare_queue(rows):
    fifo = queue.Queue(maxsize=8)
    if len(rows)>fifo.maxsize:
        raise OverflowError("Eight rows per cold episode")
    for row in rows:
        fifo.put_nowait(row)
    return fifo


def schema(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY,digest TEXT,profile TEXT,arm TEXT,
            state TEXT,output TEXT DEFAULT '[]',latency_ms REAL,attempts INTEGER DEFAULT 0,
            transmitted INTEGER DEFAULT 0,documents INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS outbox(id TEXT,event TEXT,payload TEXT,sent INTEGER DEFAULT 0,
            PRIMARY KEY(id,event));
    """)


def store_event(db, who, name, fields):
    payload = dict(event=name,identifier=who,timestamp=time.time_ns()//1_000_000,**fields)
    db.execute("INSERT OR IGNORE INTO outbox(id,event,payload) VALUES(?,?,?)",
               (who,name,json.dumps(payload)))
