"""Run a real local server and complete the new-building lifecycle in Chromium."""

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def exercise(p, tmp):
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    p.set_default_timeout(15000)
    button = lambda name: p.get_by_role("button", name=name, exact=True)
    p.goto(url, wait_until="networkidle")
    expect(p.locator(".buildings tbody tr")).to_have_count(6)
    button("Savings").click()
    expect(button("Savings")).to_have_attribute("aria-pressed", "true")
    button("Usage").click()
    p.get_by_label("Search buildings").fill("Boston")
    expect(p.locator(".buildings tbody tr")).to_have_count(1)
    p.locator(".site").click()
    expect(p.locator("h1")).to_have_text("Linden House")
    expect(p.locator(".confidence")).to_contain_text("inconclusive")
    print("PASS  Demo analytics, filtering and uncertainty", flush=True)
    button("Scenarios").click()
    p.get_by_label("Expected reduction").fill("0")
    expect(p.locator(".scenario")).to_contain_text("No payback")
    p.get_by_label("Expected reduction").fill("105")
    expect(p.get_by_role("alert")).to_be_visible()
    p.get_by_label("Workspace", exact=True).select_option("own")
    button("Import building").click()
    for name, v in {
        "name": "Harbor Point",
        "city": "Seattle",
        "kind": "Office",
        "measure": "Heat pump",
        "area": "11600",
        "upgrade": "2025-01",
    }.items():
        p.locator(f'input[name="{name}"]').fill(v)
    csv = p.get_by_label("Choose monthly CSV")
    csv.set_input_files({"name": "empty.csv", "mimeType": "text/csv", "buffer": b""})
    expect(p.get_by_role("alert")).to_have_text("The CSV is empty.")
    csv.set_input_files({"name":"invalid.csv","mimeType":"text/csv","buffer":b"\xffbad"})
    expect(p.get_by_role("alert")).to_contain_text("UTF-8",timeout=2500)
    csv.set_input_files(ROOT / "examples/harbor.csv")
    button("Check readings").click()
    expect(p.locator("dialog .callout")).to_contain_text("estimated savings")
    button("Save building").click()
    expect(p.locator(".intro")).to_contain_text("Revision 1")
    print("PASS  Scenarios, CSV validation, preview and import", flush=True)
    button("Record inspection").click()
    p.locator("dialog input[type=file]").set_input_files(
        ROOT / "examples/inspection.json"
    )
    expect(p.locator("textarea")).to_have_value('Check "B2" fan.\nGood.')
    p.locator("dialog input[type=file]").set_input_files(
        {"name":"wrong.json","mimeType":"application/json","buffer":b"{}"}
    )
    expect(p.get_by_role("alert")).to_contain_text("valid RetrofitDelta")
    expect(p.locator("textarea")).to_have_value('Check "B2" fan.\nGood.',timeout=2000)
    import json
    fixture = json.loads((ROOT / "examples/inspection.json").read_text())
    data = json.dumps(fixture | {"note":"incoming"}).encode()
    for invalid in (b"bad\xfftext", b"bad\\ud800text"):
        p.locator("dialog input[type=file]").set_input_files(
            {"name":"broken.json","mimeType":"application/json","buffer":data.replace(b"incoming",invalid)}
        )
        expect(p.locator("dialog input[type=file]")).to_be_enabled()
        expect(p.get_by_role("alert")).to_contain_text("draft is unchanged",timeout=2000)
        expect(p.locator("textarea")).to_have_value('Check "B2" fan.\nGood.')
    for patch in ({"building":"Different"}, {"date":"2025-02-29"}, {"note":" "}, {"inspector":"a"*101}):
        p.locator("dialog input[type=file]").set_input_files(
            {"name":"bad.json","mimeType":"application/json","buffer":json.dumps(fixture | patch).encode()}
        )
        expect(p.get_by_role("alert")).to_have_text(
            "This note is for a different building." if "building" in patch
            else "Select a valid RetrofitDelta field note. Your draft is unchanged."
        )
        expect(p.locator("textarea")).to_have_value('Check "B2" fan.\nGood.')
    p.locator("dialog input[type=file]").set_input_files(ROOT / "examples/inspection.json")
    expect(p.get_by_role("alert")).to_have_count(0)
    button("Save inspection").click()
    expect(p.locator("article")).to_contain_text("B2")
    button("Update readings").click()
    p.locator("input[name=measure]").fill("Lighting and heat pump")
    csv.set_input_files(ROOT / "examples/harbor.csv")
    button("Check readings").click()
    button("Save building").click()
    expect(p.locator(".intro")).to_contain_text("Revision 2")
    p.get_by_label("Revision", exact=True).select_option("1")
    with p.expect_download() as dl:
        p.get_by_role("link", name="Model JSON").click()
    assert "Heat pump" in dl.value.path().read_text()
    with p.expect_download() as dl:
        p.get_by_role("link", name="CSV").click()
    assert dl.value.path().read_text().count("\n") == 37
    pdf = p.pdf(format="A4", print_background=True, path=str(tmp / "report.pdf"))
    assert pdf.startswith(b"%PDF") and len(pdf) > 10000
    print(
        "PASS  Android JSON import, revision history, CSV, JSON and PDF exports",
        flush=True,
    )
    for width in (1440, 1024, 768, 390, 320):
        p.set_viewport_size({"width": width, "height": 850})
        p.wait_for_timeout(150)
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    button("Open menu").click()
    button("Overview").click()
    expect(p.locator(".site")).to_have_count(1)
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    p.locator(".site").click()
    button("Delete building").click()
    button("Cancel").click()
    button("Delete building").click()
    button("Delete permanently").click()
    expect(p.locator(".empty")).to_contain_text("Start your portfolio")
    assert not errors, errors
    print("PASS  Mobile layout, menu, delete confirmation and empty state", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}/"
        env = dict(os.environ, DATABASE_URL=str(tmp / "browser.sqlite"))
        server = subprocess.Popen(
            [os.getenv("SERVER_PYTHON", sys.executable), "run.py", "--port", str(port)],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
        )
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(300):
                if server.poll() is not None:
                    raise RuntimeError("Server exited")
                try:
                    with opener.open(url, timeout=1):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Server startup timed out")
            with sync_playwright() as pw:
                b = pw.chromium.launch(
                    executable_path=os.getenv("CHROMIUM"),
                    args=os.getenv("CHROME_ARGS", "").split(),
                )
                try:
                    exercise(b.new_page(viewport={"width": 1440, "height": 1000}), tmp)
                finally:
                    b.close()
        finally:
            server.terminate()
            server.wait(timeout=15)
