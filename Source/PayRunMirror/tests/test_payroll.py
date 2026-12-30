import json
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from fastapi.testclient import TestClient

import server
from analytics import totals
from payroll import check, sample

P = "2026-03"


class Engine(unittest.TestCase):
    def test_full_oracle(self):
        files, truth = sample()
        run = check(P, files)
        self.assertEqual(
            Counter((x["employee"], x["rule"]) for x in run["items"]), truth
        )
        self.assertEqual(len(run["items"]), 240)
        self.assertEqual(len({x["employee"] for x in run["items"]}), 90)
        files["proposed"] = files["parallel"]
        del files["previous"]
        self.assertEqual(check(P, files)["items"], [])

    def test_expected_amounts(self):
        import csv
        from decimal import Decimal

        files, _ = sample()
        rows = {
            x["employee"]: x
            for x in csv.DictReader(files["parallel"].decode().splitlines())
        }
        fields = {
            "Missing payment": "net",
            "Overtime": "ot",
            "Bonus": "bonus",
            "Deduction": "deduction",
            "Net pay": "net",
            "Base pay": "base",
            "Leave balance": "leave",
            "Arithmetic": "net",
        }
        for x in check(P, files)["items"]:
            rule = x["rule"].removeprefix("Parallel ").capitalize()
            if rule in fields:
                expected = Decimal(rows[x["employee"]][fields[rule]])
                self.assertEqual(Decimal(x["expected"]), expected)
            self.assertEqual(
                Decimal(x["actual"]) - Decimal(x["expected"]), Decimal(x["difference"])
            )

    def test_history_only_employee(self):
        files, _ = sample(1)
        files["previous"] = files["previous"].replace(b"E00001", b"OLD1")
        files["proposed"] = files["parallel"]
        self.assertEqual(
            check(P, files)["items"][0]["rule"], "Prior employee absent from roster"
        )

    def test_half_cent(self):
        f, _ = sample(1)
        f["approved"] = f["approved"].replace(b",15,23.75,", b",1,0.20,")
        f["proposed"] = f["parallel"]
        overtime = next(x for x in check(P, f)["items"] if x["rule"] == "Overtime")
        self.assertEqual(overtime["expected"], "0.01")

    def test_invalid(self):
        f, _ = sample(3)
        for field, bad in [
            ("approved", b""),
            ("parallel", b"bad"),
            ("approved", f["approved"].replace(b"2000,", b"2000.001,")),
            ("previous", f["previous"].replace(b"2026-02", b"2026-01")),
            ("approved", f["approved"].replace(b"E00002", b"E00001")),
            ("proposed", b"\xff"),
            ("approved", f["approved"].replace(b"USD,USD,1,", b"USD,USD,2,")),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(P, f | {field: bad})

    def test_canceling_errors(self):
        f, _ = sample(1)
        row = f["parallel"].decode().splitlines()[1].split(",")
        row[3] = "1999.99"
        row[4] = "0.01"
        files = {
            "approved": f["approved"],
            "proposed": f["parallel"].splitlines()[0] + b"\n" + ",".join(row).encode(),
        }
        self.assertEqual(
            [x["rule"] for x in check(P, files)["items"]], ["Base pay", "Bonus"]
        )
        self.assertEqual(check(P, files, tolerance=1)["items"], [])
        self.assertIn(
            "Overtime", [x["rule"] for x in check(P, files, multiplier=200)["items"]]
        )

    def test_unapproved_and_currency(self):
        f, _ = sample(1)
        files = {
            "approved": f["approved"],
            "proposed": f["parallel"].replace(b"USD", b"EUR"),
        }
        self.assertIn("Currency mismatch", check(P, files)["items"][0]["rule"])
        files["proposed"] = f["parallel"].replace(b"E00001", b"E99999")
        self.assertEqual(
            [x["rule"] for x in check(P, files)["items"]],
            ["Missing payment", "Unapproved employee"],
        )

    def test_analytics(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.csv"
            p.write_text(
                "currency,rule,unit,difference\nUSD,Bonus,money,1.20\nUSD,Bonus,money,-0.30\nJPY,Bonus,money,3\n"
            )
            self.assertEqual(str(totals(p)[1][-1]), "0.900")


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        server.HOME = Path(self.tmp.name)
        os.environ.pop("PM_POSTGRES", None)
        if os.getenv("PM_TEST_POSTGRES"):
            os.environ["PM_POSTGRES"] = os.environ["PM_TEST_POSTGRES"]
        server.init()
        self.c = TestClient(server.app)
        self.r, self.m, self.e = [
            {"Authorization": "Bearer " + v}
            for v in json.loads((server.HOME / "accounts.json").read_text()).values()
        ]

    def test_bad_account_configuration(self):
        account_file = server.HOME / "accounts.json"
        for bad in ['{', 'null', '[]', '{}', '{"reviewer:test": 4}',
                    '{"reviewer:test": ["bad"]}', '{"reviewer:test": "short"}']:
            with self.subTest(config=bad):
                account_file.write_text(bad)
                client = TestClient(server.app, raise_server_exceptions=False)
                response = client.get("/api", headers=self.r)
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json(), {"detail":"Check accounts.json for readable, unique account IDs and valid keys."})

    def test_duplicate_account_names(self):
        path = server.HOME / "accounts.json"
        key = self.r["Authorization"].split()[1]
        path.write_text('{"reviewer:analyst":"' + "x"*32 + '","reviewer:analyst":"' + key + '"}')
        self.assertEqual(self.c.get("/api", headers=self.r).status_code, 503)

    def test_reject_coerced_review_coordinates(self):
        files, _ = sample(2)
        run = server.make("reviewer:analyst", P, files, [])
        url = "/api/" + run["id"]
        action = dict(action="Accepted", version=1, index=0, note="Reviewed")
        for patch in [{"index": False}, {"version": True}, {"index": "0"}, {"index": 0.0}]:
            with self.subTest(patch=patch):
                response = self.c.post(url, headers=self.r, json=action | patch)
                self.assertEqual(response.status_code, 422)
        self.assertEqual(self.c.get(url, headers=self.r).json(), run)

    def test_subsecond_run_order(self):
        from datetime import datetime, timezone
        from unittest.mock import patch
        from uuid import uuid4
        files, _ = sample(2)
        base = datetime(2026, 5, 1, 10, 0, 0, tzinfo=timezone.utc)
        ids = sorted([uuid4(), uuid4()])
        with patch.object(server, "datetime") as clock, patch.object(server.uuid, "uuid4", side_effect=ids):
            for us in (123000, 789000):
                clock.now.return_value = base.replace(microsecond=us)
                server.make("reviewer:analyst", P, files, [])
        results = self.c.get("/api", headers=self.r).json()["runs"]
        self.assertEqual([r["id"] for r in results if r["id"] in {u.hex for u in ids}],
                         [ids[1].hex, ids[0].hex])

    def test_workflow(self):
        c = self.c
        self.assertEqual(c.get("/api").status_code, 401)
        self.assertEqual(c.post("/api/demo", headers=self.e).status_code, 403)
        f, _ = sample(1)
        files = {
            "approved": ("a.csv", f["approved"]),
            "proposed": ("b.csv", f["parallel"]),
        }
        response = c.post(
            "/api/import", headers=self.r, files=files, data={"period": P}
        )
        self.assertEqual(response.status_code, 200, response.text)
        url = "/api/" + response.json()["id"]
        self.assertEqual(c.get(url, headers=self.e).status_code, 403)
        self.assertNotIn("employees", c.get("/api", headers=self.e).text)

        def post(h, a, v, code):
            result = c.post(
                url,
                headers=h,
                json=dict(action=a, version=v, index=0, note="checked evidence"),
            )
            self.assertEqual(result.status_code, code, result.text)

        post(self.e, "Request", 1, 200)
        post(self.r, "Accepted", 1, 409)
        post(self.m, "Approve", 2, 409)
        post(self.r, "Correction needed", 2, 200)
        post(self.m, "Approve", 3, 409)
        post(self.r, "Accepted", 3, 200)
        post(self.r, "Approve", 4, 403)
        post(self.m, "Approve", 4, 200)
        post(self.r, "Open", 5, 409)
        record = c.get(url, headers=self.m).json()
        self.assertEqual(len(record["history"]), 5)
        self.assertTrue(record["approved"])
        self.assertEqual(c.delete(url + "?version=5", headers=self.r).status_code, 403)
        self.assertEqual(c.delete(url + "?version=5", headers=self.m).status_code, 200)
        self.assertEqual(c.get(url, headers=self.m).status_code, 404)
