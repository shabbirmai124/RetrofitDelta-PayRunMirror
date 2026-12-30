"""Check an extracted desktop package in isolation. Use --native on Windows."""

import argparse
import threading
import queue
import datetime
import os
import sys
import subprocess
import tempfile
import json
import urllib.request
from pathlib import Path
from shutil import copytree, copy2

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
parser.add_argument("--native", action="store_true")
parser.add_argument(
    "--field-export", type=Path, help="Optional synthetic phone note only"
)
args = parser.parse_args()
if not __debug__:
    raise SystemExit("Assertions must be enabled.")
root = args.folder.resolve()
pay = (root / "app/payroll.py").exists()
name = "PayRunMirror" if pay else "RetrofitDelta"
if args.native:
    assert os.name == "nt", "Use native mode on Windows only."
    python = root / "runtime/python.exe"
else:
    python = sys.executable
url_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

with tempfile.TemporaryDirectory(prefix="Desktop verification ") as work:
    tmp = Path(work)
    folder = root / "app"
    if not args.native:
        # Exercise the exact packaged scripts and UI using host Linux dependencies.
        folder = tmp / "app"
        copytree(root / "app", folder)
        executable = (
            "target/release/payrun-engine"
            if pay
            else "engine/target/release/retrofit-engine"
        )
        copy2(Path(name) / executable, folder / executable)
    env = dict(os.environ, LOCALAPPDATA=str(tmp), USERPROFILE=str(tmp), HOME=str(tmp))
    if not args.native:
        import site

        env["PYTHONPATH"] = os.pathsep.join(
            [site.getusersitepackages(), os.environ.get("PYTHONPATH", "")]
        )
    server = subprocess.Popen(
        [str(python), "-B", str(folder / "service.py")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        cwd=root,
        env=env,
    )
    try:
        result = queue.Queue()
        threading.Thread(
            target=lambda: result.put(server.stdout.readline()), daemon=True
        ).start()
        try:
            ready = result.get(timeout=120).decode("ascii").split()
        except queue.Empty:
            raise TimeoutError(
                "Local service took over 120 seconds to start."
            ) from None
        assert len(ready) == 2 and ready[0] == "READY", (
            "Desktop service did not report readiness."
        )
        url = "http://127.0.0.1:" + str(int(ready[1]))

        def get(route, auth=None, body=None):
            headers = {"Authorization": "Bearer " + auth} if auth else {}
            if not pay and body is not None:
                headers.update({"X-Retrofit": "1", "Content-Type": "application/json"})
            request = urllib.request.Request(url + route, data=body, headers=headers)
            with url_opener.open(request, timeout=90) as response:
                return response.read()

        assert b"<html" in get("/").lower()
        if pay:
            keys = json.loads((tmp / ".payrunmirror/accounts.json").read_text())
            reviewer = keys["reviewer:analyst"]
            assert json.loads(get("/api", reviewer))["runs"] == []
            demo = json.loads(get("/api/demo", reviewer, b""))
            assert demo["employees"] == 10000 and len(demo["items"]) == 240
            assert len({i["employee"] for i in demo["items"]}) == 90
            assert json.loads(get("/api", reviewer))["runs"][0]["count"] == 240
            assert (
                json.loads(get("/api/" + demo["id"], reviewer))["items"]
                == demo["items"]
            )
            print("PayRunMirror passed login and 10,000-employee verification.")
        else:
            data = json.loads(get("/api/portfolio"))
            assert len(data["sites"]) == 6 and len(data["series"]) == 12
            assert data["engine"] == "Rust + SciPy"
            for s in data["sites"]:
                assert s["result"]["low"] <= s["truth"] <= s["result"]["high"]
            print("RetrofitDelta passed all six native-engine baseline checks.")
            sample = dict(
                building="Harbor Point",
                inspector="QA",
                category="HVAC",
                status="Observed",
                note="Checked fan B2",
                date="2026-01-03",
            )
            if args.field_export:
                if args.field_export.stat().st_size > 4096:
                    raise ValueError("Unexpected test file size.")
                candidate = json.loads(
                    args.field_export.read_text(encoding="utf-8-sig")
                )
                assert isinstance(candidate, dict) and isinstance(
                    candidate.get("date"), str
                )
                sample["date"] = datetime.date.fromisoformat(
                    candidate["date"]
                ).isoformat()
                assert sample == candidate, "Use only the synthetic QA note."
            building = sample.pop("building")
            body = dict(
                name=building,
                city="Seattle",
                kind="Office",
                measure="Heat pump",
                area=11600,
                upgrade="2025-01",
                csv=(folder / "examples/harbor.csv").read_text(encoding="utf-8"),
            )

            def post(route, doc):
                return json.loads(get(route, body=json.dumps(doc).encode()))

            site = post("/api/sites", body)
            assert site["name"] == building
            note = post("/api/sites/" + site["id"] + "/notes", sample)
            saved = json.loads(get("/api/portfolio?demo=false"))["sites"]
            assert len(saved) == 1 and saved[0]["notes"] == [note]
            assert all(note[k] == v for k, v in sample.items())
            print("Inspection save and readback passed.")
    finally:
        try:
            server.stdin.close()
        except BrokenPipeError:
            pass
        try:
            assert server.wait(timeout=30) == 0
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
            raise
    print(name, "service exited when the launcher pipe closed.")
