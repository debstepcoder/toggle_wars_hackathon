import time

SAMPLE = (("Aster", (30, 60, 90)), ("Birch", (120,)), ("Cedar", ()), ("Elm", ()), ("Fern", ()))
KEYS = ("order", "identity", "shopper")
LABELS = ("Average per order", "Mean per identity", "Revenue per shopper")
TARGETS = {1: "order", 2: "shopper"}


def formulas(baskets):
    revenue = sum(sum(orders) for orders in baskets)
    count = sum(map(len, baskets))
    n = len(baskets)
    personal = sum(sum(orders) / len(orders) for orders in baskets if orders)
    return (revenue / count if count else None, personal / n if n else None,
            revenue / n if n else None)


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS participants(id TEXT PRIMARY KEY, arm TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS saves(id TEXT, task INTEGER, choice TEXT, event TEXT,
            stamp INTEGER, sent INTEGER DEFAULT 0, PRIMARY KEY(id,task));
    """)


def save_first(db, identity, task, choice):
    if task not in TARGETS or choice not in KEYS:
        raise ValueError("Unknown task or formula")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM participants WHERE id=?", (identity,)).fetchone():
            raise ValueError("Open the editor first")
        if task == 2 and not db.execute("SELECT 1 FROM saves WHERE id=? AND task=1", (identity,)).fetchone():
            raise ValueError("Complete the first task")
        prefix = "aov" if task == 1 else "revenue"
        event = prefix + ("_correct" if choice == TARGETS[task] else "_wrong")
        return bool(db.execute("INSERT OR IGNORE INTO saves(id,task,choice,event,stamp) VALUES(?,?,?,?,?)",
                               (identity, task, choice, event, time.time_ns()//1_000_000)).rowcount)
