import json
import os
import sqlite3

db = sqlite3.connect("file:"+os.environ["REVIEW_DB"]+"?mode=ro", uri=True)
counts = {}
for arm, n in db.execute("SELECT arm,count(*) FROM participants GROUP BY arm"):
    stats = {"n": n}
    for prefix in ("aov", "revenue"):
        for outcome in ("correct", "wrong"):
            event = prefix+"_"+outcome
            stats[event] = db.execute("SELECT count(*) FROM saves JOIN participants USING(id) WHERE arm=? AND event=?", (arm,event)).fetchone()[0]
        stats[prefix+"_miss"] = n-stats[prefix+"_correct"]-stats[prefix+"_wrong"]
    counts[{"A":"control","B":"preview"}[arm]] = stats
assert not db.execute("SELECT 1 FROM saves WHERE sent=0").fetchone(), "Undelivered saves"
print(json.dumps(counts))
