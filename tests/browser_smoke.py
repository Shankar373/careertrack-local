"""Optional end-to-end test. Requires Python Playwright and local Chromium."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

with tempfile.TemporaryDirectory() as tmp:
    child = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:create_app", "--factory", "--host", "127.0.0.1", "--port", "8765"], env={**os.environ,"TRACKER_DB":str(Path(tmp)/"smoke.sqlite")})
    try:
        for attempt in range(40):
            try:
                with urlopen("http://127.0.0.1:8765/api/health", timeout=0.5) as response:
                    if response.status == 200: break
            except OSError: time.sleep(0.25)
        else: raise RuntimeError("Local test server did not start")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH","/usr/bin/chromium"), headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--single-process","--disable-gpu"])
            page = browser.new_page()
            page.goto("http://127.0.0.1:8765")
            expect(page.get_by_role("heading",name="CareerTrack")).to_be_visible()
            page.get_by_label("Company",exact=True).fill("Example Labs")
            page.get_by_label("Role",exact=True).fill("Junior Developer")
            page.get_by_role("button",name="Add application").click()
            expect(page.get_by_role("heading",name="Junior Developer")).to_be_visible()
            page.get_by_role("button",name="Edit").click()
            page.get_by_label("Status",exact=True).select_option("Interview")
            page.get_by_role("button",name="Save changes").click()
            page.get_by_label("Filter").select_option("Interview")
            expect(page.get_by_role("heading",name="Junior Developer")).to_be_visible()
            page.reload()
            expect(page.get_by_role("heading",name="Junior Developer")).to_be_visible()
            page.get_by_label("Company",exact=True).fill("example labs")
            page.get_by_label("Role",exact=True).fill("Junior Developer")
            page.get_by_role("button",name="Add application").click()
            expect(page.get_by_role("alert")).to_contain_text("already tracked")
            page.on("dialog",lambda dialog: dialog.accept())
            page.get_by_role("button",name="Delete").click()
            expect(page.get_by_text("No matching applications.")).to_be_visible()
            browser.close()
        print("Browser smoke passed: create, edit, filter, reload, duplicate, delete.")
    finally:
        child.terminate()
        child.wait(timeout=5)
