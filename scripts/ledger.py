"""Print aggregate enrollment, coverage and first-choice rates from local records."""
import json
import os
import sqlite3

db = sqlite3.connect("file:" + os.environ["REVIEW_DB"] + "?mode=ro", uri=True)
for arm, enrolled in db.execute("SELECT arm,count(*) FROM reviewers GROUP BY arm ORDER BY arm"):
    for case in ("inconclusive", "conclusive"):
        choices = dict(db.execute("""
            SELECT choice, count(*) FROM decisions JOIN reviewers USING(id)
            WHERE arm=? AND scenario=? GROUP BY choice
        """, (arm, case)))
        answered = sum(choices.values())
        shipped = choices.get("ship", 0)
        print(json.dumps(dict(arm=arm, case=case, enrolled=enrolled, choices=choices,
            unanswered=enrolled-answered, coverage=answered/enrolled, ship_per_exposed=shipped/enrolled,
            ship_per_answered=shipped/answered if answered else None)))
