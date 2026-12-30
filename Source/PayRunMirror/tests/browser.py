"""Optional real browser smoke test using an isolated local application."""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

from analytics import totals

with tempfile.TemporaryDirectory() as temp:
    env = dict(os.environ, PM_HOME=temp)
    env.pop("PM_POSTGRES", None)
    process = subprocess.Popen([sys.executable, "server.py"], env=env)
    try:
        url = "http://127.0.0.1:8787/"
        for _ in range(400):
            if process.poll() is not None:
                raise RuntimeError("Test server stopped")
            try:
                urllib.request.urlopen(url, timeout=1).close()
                break
            except OSError:
                time.sleep(0.1)
        accounts = json.loads((Path(temp) / "accounts.json").read_text())
        with sync_playwright() as pw:
            b = pw.chromium.launch(
                executable_path=os.getenv("CHROME"), args=["--disable-gpu"] + os.getenv("CHROME_ARGS", "").split()
            )
            page = b.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(url)
            page.locator("input").fill(accounts["reviewer:analyst"])
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("Run 10,000-employee demo").click()
            page.get_by_text("240 results").wait_for()
            page.get_by_placeholder("Search ID, rule, currency").fill("E00001")
            page.get_by_text("E00001", exact=True).click()
            page.get_by_placeholder("Decision and evidence").fill(
                "Synthetic demo evidence"
            )
            page.get_by_text("Accept variance").click()
            page.locator("td em").get_by_text("Accepted").wait_for()
            with page.expect_download() as d:
                page.get_by_text("CSV", exact=True).click()
            path = Path(temp) / "out.csv"
            d.value.save_as(path)
            assert sum(x[3] for x in totals(path)) == 240
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.get_by_text("New run").click()
            for k in ["approved", "proposed", "parallel", "previous"]:
                page.locator(f"input[name={k}]").set_input_files(f"examples/{k}.csv")
            for field in ("previous", "parallel"):
                optional = page.locator(f"input[name={field}]")
                optional.set_input_files({"name":"empty.csv", "mimeType":"text/csv", "buffer":b""})
                page.get_by_text("Verify files").click()
                page.get_by_text(
                    f"The {field} CSV is empty. Choose a populated file or clear this field.",
                    exact=True
                ).wait_for(timeout=2500)
                optional.set_input_files(f"examples/{field}.csv")
            page.get_by_text("Verify files").click()
            page.get_by_text("240 results").wait_for()
            page.get_by_text("New run").click()
            page.locator("input[name=approved]").set_input_files("examples/approved.csv")
            page.locator("input[name=proposed]").set_input_files("examples/parallel.csv")
            page.get_by_text("Verify files").click()
            page.locator(".metrics").wait_for()
            assert page.locator(".metrics strong").all_text_contents() == ["10,000","0","0","0"]
            assert not errors, errors
            print("Browser workflow passed", b.version)
            b.close()
    finally:
        process.terminate()
        process.wait()
