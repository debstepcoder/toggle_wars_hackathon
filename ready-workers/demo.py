"""Single CSV import or a fixed 36-episode campaign over loopback HTTP."""
import argparse
import json
from pathlib import Path
from uuid import uuid4
import requests

p=argparse.ArgumentParser()
p.add_argument("--campaign",action="store_true")
p.add_argument("--file",type=Path,default=Path(__file__).with_name("example.csv"))
p.add_argument("--profile",choices=["healthy","document-unavailable","degraded-recovery"],default="healthy")
args=p.parse_args()
data=args.file.read_bytes()
profiles=["healthy","document-unavailable","degraded-recovery"]*12 if args.campaign else [args.profile]
for profile in profiles:
    url="http://127.0.0.1:8094/imports/"+str(uuid4())
    def submit():
        return requests.post(url,params={"profile":profile},data=data,headers={"Content-Type":"text/csv"},timeout=15)
    response=submit()
    response.raise_for_status()
    result=response.json()
    if args.campaign:
        assert data==Path(__file__).with_name("example.csv").read_bytes()
        exact=result["output"]==[["alpha",1230],["bravo",7],["charlie",105],["delta",20000]]
        assert (result["state"]=="correct")==bool(exact and result["latency_ms"]<=1000)
        assert submit().json()==result
    print(json.dumps(result),flush=True)
