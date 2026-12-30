"""Deterministic training fixtures with a paired no-retrofit trajectory."""

from math import cos, sin, tau
from random import Random

from .model import check_month, to_csv

SITES = [
    (
        "Harbor Point",
        "Seattle",
        "Office",
        "Heat pump upgrade",
        11600,
        12,
        10,
        0.221,
        0.136,
        0.12,
        0,
    ),
    (
        "Meridian Hall",
        "Chicago",
        "Education",
        "Insulation and lighting",
        8200,
        10,
        16,
        0.164,
        0.159,
        0.37,
        0.06,
    ),
    (
        "Cedar Exchange",
        "Austin",
        "Retail",
        "Chiller replacement",
        6500,
        21,
        10,
        0.128,
        0.122,
        0.39,
        0.18,
    ),
    (
        "Atrium West",
        "Denver",
        "Office",
        "Controls and ventilation",
        9400,
        11,
        14,
        0.191,
        0.142,
        0.43,
        0.10,
    ),
    (
        "Linden House",
        "Boston",
        "Residential",
        "LED retrofit",
        4800,
        12,
        13,
        0.025,
        0.219,
        0.27,
        0,
    ),
    (
        "Northline Works",
        "Portland",
        "Industrial",
        "Motor upgrades",
        13800,
        13,
        9,
        0.096,
        0.105,
        0.19,
        0.08,
    ),
]


def simulate(i, rate=None, seed=42):
    name, city, kind, upgrade, area, temp, amp, fraction, price, carbon, pv = SITES[i]
    if rate is not None:
        fraction = rate
    rng = Random(seed + i)
    rows = []
    truth = 0
    for k in range(36):
        month = f"{2023 + k // 12}-{k % 12 + 1:02}"
        d = check_month(month)[1]
        phase = tau * ((k % 12) - 0.4) / 12
        t = round(temp - amp * cos(phase) + rng.uniform(-1.2, 1.2), 2)
        occ = round(78 + rng.uniform(-10, 10) - 5 * sin(phase), 2)
        hours = round(d * (10 + rng.uniform(-1.3, 1.3)), 1)
        base = area * (
            d
            * (
                0.058
                + 0.013 * max(18 - t, 0)
                + 0.016 * max(t - 22, 0)
                + 0.125 * occ / 100
                + 0.02 * sin(phase)
            )
            + 0.009 * hours
        )
        counter = base + rng.gauss(0, 0.022 * base)
        delta = fraction * base if k >= 24 else 0
        truth += delta
        rows.append(
            {
                "month": month,
                "kwh": round(counter - delta, 2),
                "temp_c": t,
                "occupancy_pct": occ,
                "hours": hours,
                "solar_kwh": round(area * 0.31 * d * pv * (1 - 0.52 * cos(phase)), 2),
                "rate_usd": price,
                "kg_per_kwh": carbon,
            }
        )
    return {
        "name": name,
        "city": city,
        "kind": kind,
        "measure": upgrade,
        "area": area,
        "upgrade": "2025-01",
        "csv": to_csv(rows),
    }, truth
