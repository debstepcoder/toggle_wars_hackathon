"""Optional verification dependency: pip install playwright && playwright install chromium."""
import json
import os
from playwright.sync_api import sync_playwright

seen = set()
tested = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_PATH"),args=["--no-sandbox","--disable-dev-shm-usage"])
    for i in range(40):
        context = browser.new_context()
        page = context.new_page()
        page.goto("http://127.0.0.1:8090")
        page.get_by_text("Task 1 of 2",exact=False).wait_for()
        arm = "preview" if page.locator(".calc").count() else "control"
        for width in (390,1280):
            page.set_viewport_size({"width":width,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for radio in page.get_by_role("radio").all():
                assert radio.is_visible()
            assert page.get_by_role("button",name="Save metric").is_visible()
            if arm=="preview":
                assert [b.inner_text() for b in page.locator(".calc b").all()]==["= $75.00","= $36.00","= $60.00"]
        page.get_by_role("radio").nth(i%3).check()
        page.get_by_role("button",name="Save metric").click()
        page.get_by_role("heading",name="Revenue per exposed shopper").wait_for()
        page.reload()
        page.get_by_role("radio").nth((i+1)%3).check()
        page.get_by_role("button",name="Save metric").click()
        page.get_by_role("heading",name="Both metrics saved.").wait_for()
        tested.append(arm)
        seen.add(arm)
        context.close()
        if len(seen)==2:
            break
    assert len(seen)==2
    print(json.dumps({"chromium":browser.version,"sessions":tested,"widths":[390,1280]}))
    browser.close()
