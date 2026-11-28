"""Drive the simulation-only local HTTP entry point and print aggregate ledger."""
import collections
import http.cookiejar
import json
import re
import socket
import time
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8080"
counts = collections.defaultdict(collections.Counter)
for attempt in range(120):
    try:
        socket.create_connection(("127.0.0.1", 8080), timeout=3).close()
        break
    except OSError:
        time.sleep(2)
else:
    raise RuntimeError("Simulation review service never became ready")

for i in range(24):
    browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    page = browser.open(BASE).read().decode()
    arm = "control" if "Winner: variant." in page else "uncertainty"
    expected = "Winner: variant." if arm == "control" else "Not enough evidence yet"
    assert expected in page
    assert expected in browser.open(BASE).read().decode()
    counts[arm]["n"] += 1
    for j, case in enumerate(("inconclusive", "conclusive")):
        choice = ("ship", "keep", "wait")[(i+j) % 3]
        token = re.search(r'name="token" value="([^"]+)"', page)[1]
        data = urllib.parse.urlencode(dict(case=case, choice=choice, token=token)).encode()
        page = browser.open(BASE+"/decision", data).read().decode()
        replay = browser.open(BASE+"/decision", data.replace(b"choice=ship", b"choice=wait")).read().decode()
        assert replay == page
        counts[arm][case+"_ship"] += int(choice == "ship")
        if j == 0:
            assert ('value="conclusive"' in page and
                    ("Winner: variant." if arm == "control" else "Evidence supports the variant") in page)
    assert "Reviews complete" in page
assert len(counts) == 2, counts
print(json.dumps(counts))
