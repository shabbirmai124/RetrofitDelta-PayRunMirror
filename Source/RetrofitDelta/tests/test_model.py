import unittest

import numpy as np

from retrofit import model
from retrofit.demo import SITES, simulate


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.sample, self.truth = simulate(0)
        self.rows = model.parse_csv(self.sample["csv"])

    def fit(self):
        return model.analyze(self.rows, "2025-01", 11600)

    def test_synthetic_recovery(self):
        for i in range(len(SITES)):
            data, truth = simulate(i)
            result = model.analyze(
                model.parse_csv(data["csv"]), data["upgrade"], data["area"]
            )
            self.assertLess(result["low"], truth)
            self.assertGreater(result["high"], truth)
            self.assertLess(abs(result["saved"] - truth) / result["expected"], 0.02)

    def test_reject_ambiguous_numbers(self):
        raw = self.sample["csv"].splitlines()
        for value in ("1_234", "１２３", "2_0.5"):
            row = raw[1].split(",")
            row[1] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                model.parse_csv(raw[0] + "\n" + ",".join(row))

    def test_native_equivalence(self):
        if not model.ENGINE.is_file():
            self.skipTest("Build engine in release mode for parity test.")
        np.testing.assert_allclose(
            model.design(self.rows, True), model.design(self.rows, False), atol=1e-10
        )

    def test_exact_linear_load(self):
        x = model.design(self.rows)
        expected = x @ np.array([100.0, 5.0, 12.0, 25.0, 8.0, 12.0, 1.0])
        for i, r in enumerate(self.rows):
            r["kwh"] = expected[i] * (0.8 if i >= 24 else 1)
        result = self.fit()
        self.assertAlmostEqual(result["pct"], 20)
        self.assertAlmostEqual(result["sigma"], 0)
        self.assertAlmostEqual(result["actual"], 0.8 * sum(expected[24:]))

    def test_reporting_does_not_train_model(self):
        result = self.fit()
        for r in self.rows[24:]:
            r["kwh"] *= 2
        after = self.fit()
        self.assertEqual(result["expected"], after["expected"])
        self.assertLess(after["high"], 0)

    def test_monthly_cost_and_carbon(self):
        self.rows[-1].update(rate_usd=0.4, kg_per_kwh=0.65, solar_kwh=1e8)
        result = self.fit()
        self.assertAlmostEqual(
            result["cost"], sum(r["saved"] * r["rate_usd"] for r in self.rows[24:])
        )
        self.assertAlmostEqual(
            result["carbon"],
            sum(r["saved"] * r["kg_per_kwh"] / 1000 for r in self.rows[24:]),
        )
        self.assertEqual(self.rows[-1]["bill"], 0)

    def test_aggregate_uncertainty(self):
        result = self.fit()
        from scipy.stats import t

        x = model.design(self.rows)
        v = x[24:].sum(axis=0)
        width = (
            t.ppf(0.975, 17)
            * result["sigma"]
            * np.sqrt(12 + v @ np.linalg.inv(x[:24].T @ x[:24]) @ v)
        )
        self.assertAlmostEqual(result["high"] - result["saved"], width, places=5)

    def test_part_year(self):
        self.rows = self.rows[:25]
        self.assertEqual(self.fit()["months"], 1)
        self.assertTrue(any("Less than" in f for f in self.fit()["flags"]))

    def test_non_identifiable_conditions(self):
        for r in self.rows:
            r["temp_c"] = 24.0
        self.assertLess(self.fit()["rank"], 7)
        self.rows[-1]["temp_c"] = 8
        with self.assertRaisesRegex(ValueError, "distinguish"):
            self.fit()

    def test_short_or_missing_period(self):
        for date in ["2024-12", "2026-01", "2025-13", "2025-1"]:
            with self.assertRaises(ValueError):
                model.analyze(self.rows, date, 11600)

    def test_missing_and_duplicate_months(self):
        for rows in [
            self.rows[0:2] + self.rows[3:],
            self.rows[:2] + self.rows[1:],
            list(reversed(self.rows)),
        ]:
            with self.assertRaisesRegex(ValueError, "consecutive"):
                model.parse_csv(model.to_csv(rows))

    def test_ranges_and_invalid_data(self):
        for k, v in [
            ("kwh", "NaN"),
            ("kwh", "-1"),
            ("kwh", "inf"),
            ("hours", 745),
            ("occupancy_pct", 101),
            ("rate_usd", "free"),
            ("temp_c", 90),
            ("kg_per_kwh", -1),
            ("solar_kwh", ""),
            ("month", "2022-02-01"),
        ]:
            with self.subTest(k=k, v=v), self.assertRaises(ValueError):
                model.parse_csv(model.to_csv([{**self.rows[0], k: v}]))

    def test_header_and_roundtrip(self):
        self.assertEqual(model.parse_csv("\ufeff" + model.to_csv(self.rows)), self.rows)
        for bad in ["", "date,kWh\n", "month"]:
            with self.assertRaises(ValueError):
                model.parse_csv(bad)
        self.assertEqual(self.rows[13]["days"], 29)

    def test_zero_baseline(self):
        for row in self.rows:
            row["kwh"] = 0
        with self.assertRaises(ValueError):
            self.fit()
