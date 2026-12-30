import json
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from retrofit.api import ROOT, create_app
from retrofit.demo import simulate


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.location = os.environ.get("TEST_PG") or Path(cls.temp.name) / "test.db"
        cls.context = TestClient(create_app(cls.location))
        cls.c = cls.context.__enter__()
        cls.c.headers.update({"X-Retrofit": "1"})
        cls.data = simulate(0)[0]

    @classmethod
    def tearDownClass(cls):
        cls.context.__exit__(None, None, None)
        cls.temp.cleanup()

    def setUp(self):
        self.url = "/api/portfolio?demo=false"
        self.assertEqual(self.c.get(self.url).json()["sites"], [])

    def create(self):
        created = self.c.post("/api/sites", json=self.data)
        self.assertEqual(created.status_code, 201)
        return "/api/sites/" + created.json()["id"]

    def test_web_assets(self):
        for path in ["/", "/app.js", "/app.css", "/inter.woff2", "/mark.svg"]:
            self.assertEqual(self.c.get(path).status_code, 200)
        self.assertEqual(self.c.get("/data/workspace.sqlite").status_code, 404)

    def test_floor_area_cannot_be_boolean(self):
        for value in [True, False]:
            response = self.c.post("/api/preview", json=self.data | {"area": value})
            self.assertEqual(response.status_code, 422)
        for value in [1, 1.5, "1050.5"]:
            response = self.c.post("/api/preview", json=self.data | {"area": value})
            self.assertEqual(response.status_code, 200)

    def test_preview(self):
        result = self.c.post("/api/preview", json=self.data)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(self.c.get(self.url).json()["sites"], [])
        self.assertEqual(
            self.c.get("/api/template.csv").content,
            (ROOT / "examples/harbor.csv").read_bytes(),
        )

    def test_invalid_import(self):
        for patch in [
            {"area": 0},
            {"name": "   "},
            {"csv": "bad"},
            {"upgrade": "2023-06"},
            {"script": "stuff"},
        ]:
            self.assertEqual(
                self.c.post("/api/sites", json={**self.data, **patch}).status_code, 422
            )

    def test_demo_and_rollup(self):
        data = self.c.get("/api/portfolio").json()
        self.assertEqual(len(data["sites"]), 6)
        self.assertEqual(len(data["series"]), 12)
        self.assertAlmostEqual(
            sum(s["result"]["saved"] for s in data["sites"]),
            sum(r["saved"] for r in data["series"]),
        )
        self.assertEqual(self.c.delete("/api/sites/demo-1?rev=1").status_code, 409)

    def test_revisions_and_persistence(self):
        path = self.create()
        edit = {**self.data, "name": "Updated"}
        self.assertEqual(self.c.put(path + "?rev=1", json=edit).status_code, 200)
        self.assertEqual(self.c.put(path + "?rev=1", json=edit).status_code, 409)
        self.assertEqual(
            self.c.get(path + "/report?rev=1").json()["name"], self.data["name"]
        )
        self.assertEqual(
            self.c.get(path + "/readings.csv?rev=1").text, self.data["csv"]
        )
        with TestClient(create_app(self.location)) as restarted:
            self.assertEqual(
                restarted.get(self.url).json()["sites"][0]["name"], "Updated"
            )
        self.assertEqual(self.c.delete(path + "?rev=1").status_code, 409)
        self.assertEqual(self.c.delete(path + "?rev=2").status_code, 200)
        self.assertEqual(self.c.get(path + "/report?rev=1").status_code, 404)

    def test_strict_note_dates(self):
        path = self.create()
        try:
            note = json.loads((ROOT / "examples/inspection.json").read_text())
            del note["building"]
            for value in [0, "0", "2025-03-18T00:00:00", "2025-02-29"]:
                with self.subTest(value=value):
                    response = self.c.post(path + "/notes", json={**note, "date":value})
                    self.assertEqual(response.status_code, 422)
            self.assertEqual(self.c.get(self.url).json()["sites"][0]["notes"], [])
        finally:
            self.c.delete(path + "?rev=1")

    def test_csv_byte_limit(self):
        raw = self.data["csv"]
        raw += ("\u2003" * 70000)
        self.assertEqual(self.c.post("/api/preview", json={**self.data,"csv":raw}).status_code, 422)

    def test_notes(self):
        path = self.create()
        note = json.loads((ROOT / "examples/inspection.json").read_text())
        del note["building"]
        self.assertEqual(self.c.post(path + "/notes", json=note).status_code, 201)
        self.assertEqual(
            self.c.post(
                path + "/notes", json={**note, "date": "2025-02-29"}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.c.get(self.url).json()["sites"][0]["notes"][0]["note"], note["note"]
        )
        self.assertEqual(self.c.delete(path + "?rev=1").status_code, 200)
        self.assertEqual(self.c.post(path + "/notes", json=note).status_code, 404)

    def test_local_guard(self):
        for headers in [
            {"Origin": "https://example.com"},
            {"Host": "example.com"},
            {"X-Retrofit": ""},
        ]:
            self.assertEqual(
                self.c.post("/api/sites", json=self.data, headers=headers).status_code,
                403,
            )
