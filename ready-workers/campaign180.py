"""Fresh local stack only. First input uses the browser upload control."""
import json
import os
from pathlib import Path
from uuid import uuid4
import requests
from playwright.sync_api import sync_playwright

out=Path(os.environ["EVIDENCE_DIR"])
out.mkdir(exist_ok=True,parents=True)
csv=Path(__file__).with_name("example.csv")
base="http://127.0.0.1:8094"
assert requests.get(base+"/ledger",timeout=3).json()==[], "Use a fresh campaign ledger"
profiles=["healthy","document-unavailable","degraded-recovery"]*60
expected=[["alpha",1230],["bravo",7],["charlie",105],["delta",20000]]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv("CHROME_PATH"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1280,"height":960})
    page.goto(base)
    page.get_by_role("heading",name="CSV import dashboard").wait_for()
    page.get_by_role("button",name="Use sample CSV").click()
    page.locator('#file').set_input_files(str(csv))
    with page.expect_response(lambda r: "/imports/" in r.url) as response:
        page.get_by_role("button",name="Import batch").click()
    assert response.value.ok
    first=response.value.json()
    page.locator("#receipt strong").wait_for()
    page.locator("#rows tr").first.wait_for()
    page.screenshot(path=str(out/"import-dashboard.png"),full_page=True)
    browser.close()
with (out/"receipts.ndjson").open("w") as file:
    for i,profile in enumerate(profiles):
        who=first["id"] if i==0 else str(uuid4())
        url=base+"/imports/"+who
        def send():
            r=requests.post(url,params={"profile":profile},data=csv.read_bytes(),timeout=15)
            r.raise_for_status()
            return r.json()
        result=first if i==0 else send()
        assert send()==result
        assert result["profile"]==profile
        assert (result["state"]=="correct")==bool(result["output"]==expected and result["latency_ms"]<=1000)
        print(json.dumps(result),file=file,flush=True)
