"""Only use the fresh Simulation stack on port 8090. Choices ignore arm."""
import re
import requests

url = "http://127.0.0.1:8090"
arms = set()
for i in range(24):
    with requests.Session() as browser:
        def get():
            r = browser.get(url, timeout=10)
            r.raise_for_status()
            return r.text
        def post(task, choice):
            return browser.post(url+"/save",data={"csrf":token,"task":task,"formula":choice},timeout=10)
        page = get()
        arm = 'class="calc"' in page
        arms.add(arm)
        assert ('class="calc"' in get()) == arm
        token = re.search('name="csrf" value="([^"]+)"',page)[1]
        assert post(2,"shopper").status_code==400
        if i%6==0:
            continue
        one = post(1,("identity","order","shopper")[i%3])
        assert one.ok and 'Task 2 of 2' in one.text
        assert post(1,"order").text==one.text
        if i%6==1:
            continue
        done = post(2,("order","identity","shopper")[i%3])
        assert done.ok and 'Both metrics saved.' in done.text
        assert post(2,"shopper").text==done.text
assert arms=={False, True}
print("24 independent sessions exercised baseline and preview.")
