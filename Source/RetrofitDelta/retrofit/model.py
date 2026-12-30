"""Monthly whole-building electricity model. Energy is gross site load in kWh."""

import calendar
import csv
import io
import math
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from scipy import linalg, stats

ROOT = Path(__file__).resolve().parents[1]
ENGINE = (
    ROOT
    / "engine"
    / "target"
    / "release"
    / ("retrofit-engine.exe" if os.name == "nt" else "retrofit-engine")
)
FIELDS = [
    "month",
    "kwh",
    "temp_c",
    "occupancy_pct",
    "hours",
    "solar_kwh",
    "rate_usd",
    "kg_per_kwh",
]
TERMS = [
    "Days",
    "Heating degree-days",
    "Cooling degree-days",
    "Occupied days",
    "Open hours",
    "Annual sine",
    "Annual cosine",
]


def check_month(month):
    if not re.fullmatch(r"(19|20|21)[0-9]{2}-(0[1-9]|1[0-2])", month):
        raise ValueError("Use YYYY-MM for months between 1900 and 2199.")
    y, m = map(int, month.split("-"))
    return y * 12 + m, calendar.monthrange(y, m)[1]


def parse_csv(raw):
    rows = []
    last = None
    reader = csv.reader(io.StringIO(raw.lstrip("\ufeff"), newline=""), strict=True)
    try:
        if [s.strip() for s in next(reader, [])] != FIELDS:
            raise ValueError("Use the CSV template header in its original order.")
        for fields in reader:
            if not fields:
                continue
            if len(rows) >= 360:
                raise ValueError("Limit each file to 360 monthly readings.")
            if len(fields) != len(FIELDS):
                raise ValueError("Expected eight fields.")
            month = fields[0].strip()
            serial, days = check_month(month)
            if last is not None and serial != last + 1:
                raise ValueError("Months must be consecutive and unique, oldest first.")
            last = serial
            row = {"month": month, "days": days}
            for key, v, lo, hi in zip(
                FIELDS[1:],
                fields[1:],
                [0, -90, 0, 0, 0, 0, 0],
                [1e10, 65, 100, days * 24, 1e10, 100, 20],
            ):
                try:
                    # Reject digit separators and Unicode lookalikes accepted by float().
                    if "_" in v or not v.isascii():
                        raise ValueError
                    n = float(v)
                except ValueError:
                    raise ValueError(f"{key} must be numeric.") from None
                if not lo <= n <= hi:
                    raise ValueError(f"{key} must be between {lo} and {hi}.")
                row[key] = n
            rows.append(row)
    except (ValueError, csv.Error) as e:
        raise ValueError(f"CSV line {reader.line_num} — {e}") from None
    return rows


def to_csv(rows):
    file = io.StringIO(newline="")
    w = csv.DictWriter(file, fieldnames=FIELDS, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return file.getvalue()


def design(rows, native=None):
    args = [
        (r["days"], r["temp_c"], r["occupancy_pct"], r["hours"], int(r["month"][-2:]))
        for r in rows
    ]
    use_native = ENGINE.is_file() if native is None else native
    if use_native:
        result = subprocess.run(
            [str(ENGINE)],
            input="".join(" ".join(map(str, a)) + "\n" for a in args),
            text=True,
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=15,
            check=True,
        )
        return np.loadtxt(io.StringIO(result.stdout), ndmin=2)
    return np.array(
        [
            [
                d,
                d * max(18 - t, 0),
                d * max(t - 22, 0),
                d * o / 100,
                h,
                d * math.sin(math.tau * (m - 1) / 12),
                d * math.cos(math.tau * (m - 1) / 12),
            ]
            for d, t, o, h, m in args
        ],
        dtype=float,
    )


def analyze(rows, upgrade, area):
    check_month(upgrade)
    n = sum(r["month"] < upgrade for r in rows)
    if n < 24 or n == len(rows):
        raise ValueError(
            "Include at least 24 months before the first upgraded month and one month from that month onward."
        )
    X = design(rows)
    x, z = X[:n], X[n:]
    y = np.array([r["kwh"] for r in rows[:n]])
    if y.mean() < 1e-9:
        raise ValueError("Baseline electricity use must be positive.")
    inv, rank = linalg.pinv(x, rtol=1e-9, return_rank=True)
    beta = inv @ y
    if np.max(abs(z - z @ inv @ x)) > 1e-5:
        raise ValueError(
            "Post-upgrade conditions require effects the baseline cannot distinguish. Check occupancy, hours and temperature coverage."
        )
    pred = z @ beta
    if np.any(pred < 1e-9) or np.any(pred > 1e11):
        raise ValueError("Invalid baseline prediction. Review the input conditions.")
    df = n - int(rank)
    residual = y - x @ beta
    sigma = float(linalg.norm(residual) / math.sqrt(df))
    tcrit = float(stats.t.ppf(0.975, df))

    def margin(a):
        return float(
            tcrit * sigma * math.sqrt(len(a) + linalg.norm(a.sum(axis=0) @ inv) ** 2)
        )

    observed = np.array([r["kwh"] for r in rows[n:]])
    savings = pred - observed
    saved = float(savings.sum())
    expected = float(pred.sum())
    width = margin(z)
    test_pred = x[-6:] @ linalg.pinv(x[:-6], rtol=1e-9) @ y[:-6]
    cv = float(np.sqrt(np.mean((test_pred - y[-6:]) ** 2)) / y.mean() * 100)
    flags = []
    if rank < x.shape[1]:
        flags.append(
            "Some model terms overlap or are constant. Interpret the combined prediction only."
        )
    if cv > 15:
        flags.append("Holdout error exceeds 15%. Review schedules and unusual bills.")
    if saved - width <= 0:
        flags.append(
            "The lower bound is at or below zero. A reduction is uncertain or consumption increased."
        )
    if len(z) < 12:
        flags.append(
            "Less than a year of post-upgrade data. Seasonal coverage is incomplete."
        )
    for key, label in [
        ("temp_c", "Temperature"),
        ("occupancy_pct", "Occupancy"),
        ("hours", "Operating schedule"),
    ]:
        a = [r[key] for r in rows[:n]]
        padding = max((max(a) - min(a)) * 0.1, 0.01)
        if any(
            r[key] < min(a) - padding or r[key] > max(a) + padding for r in rows[n:]
        ):
            flags.append(
                label
                + " extends beyond the baseline range by more than 10% of its span."
            )
    for i, r in enumerate(rows):
        r["bill"] = max(0, r["kwh"] - r["solar_kwh"]) * r["rate_usd"]
        if i < n:
            continue
        j = i - n
        r.update(
            expected=float(pred[j]),
            saved=float(savings[j]),
            cost=float(savings[j] * r["rate_usd"]),
            carbon=float(savings[j] * r["kg_per_kwh"] / 1000),
            margin=margin(z[j : j + 1]),
        )
    post = rows[n:]
    recent = sum(r["kwh"] for r in rows[-12:])
    advice = []
    if any(r["saved"] < -r["margin"] for r in post[-3:]):
        advice.append(
            "Review the latest meter readings and HVAC schedules for unexpected consumption."
        )
    if any(r["solar_kwh"] > 0 for r in post) and post[-1]["solar_kwh"] == 0:
        advice.append(
            "Verify the latest zero solar reading with the inverter and meter logs."
        )
    if np.mean(savings[-3:] / pred[-3:]) < saved / expected - 0.05:
        advice.append(
            "Recent savings have fallen. Check controls, occupancy and maintenance logs."
        )
    if not advice:
        advice.append(
            "At the next inspection, compare actual operating hours with the programmed schedule."
        )
    return {
        "expected": expected,
        "actual": float(observed.sum()),
        "saved": saved,
        "pct": 100 * saved / expected,
        "low": saved - width,
        "high": saved + width,
        "cost": sum(r["cost"] for r in post),
        "carbon": sum(r["carbon"] for r in post),
        "solar": sum(r["solar_kwh"] for r in post),
        "bill": sum(r["bill"] for r in post),
        "eui": recent / area,
        "baseline": n,
        "months": len(post),
        "start": upgrade,
        "end": post[-1]["month"],
        "sigma": sigma,
        "holdout": cv,
        "rank": int(rank),
        "df": df,
        "terms": dict(zip(TERMS, beta.tolist())),
        "flags": flags,
        "advice": advice,
    }
