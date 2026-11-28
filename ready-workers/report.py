import json,os,sqlite3,statistics
from collections import defaultdict
db=sqlite3.connect("file:"+os.environ["READY_DB"]+"?mode=ro",uri=True)
rows=db.execute("SELECT id,arm,profile,state,latency_ms,attempts,transmitted,documents FROM batches ORDER BY rowid").fetchall()
assert len(rows)==int(os.environ.get('EXPECTED_EPISODES',36)) and not db.execute("SELECT 1 FROM outbox WHERE sent=0").fetchone()
groups=defaultdict(list)
for who,arm,profile,*sample in rows:
    groups[profile,arm].append(sample)
report=[]
for (profile,arm),samples in sorted(groups.items()):
    times=[v[1] for v in samples if v[1] is not None]
    report.append(dict(profile=profile,arm=arm,n=len(samples),correct=sum(v[0]=="correct" for v in samples),
        latency_median_ms=round(statistics.median(times),2) if times else None,
        remote_attempts=sum(v[2] for v in samples),remote_transmitted=sum(v[3] for v in samples),
        document_attempts=sum(v[4] for v in samples)))
print(json.dumps({"groups":report,"episodes":[dict(id=r[0],arm=r[1],profile=r[2],state=r[3],latency_ms=r[4],remote_attempts=r[5],remote_transmitted=r[6]) for r in rows]}))
