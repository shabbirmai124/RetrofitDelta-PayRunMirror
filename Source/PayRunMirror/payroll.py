import csv
import io
import json
import os
import re
import subprocess
from collections import Counter
from datetime import date, timedelta
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE = (
    ROOT
    / "target"
    / "release"
    / ("payrun-engine.exe" if os.name == "nt" else "payrun-engine")
)
PRECISION = {
    c: 2 for c in "USD EUR GBP BDT INR CAD AUD CHF SGD AED PKR BRL ZAR CNY".split()
} | {"JPY": 0, "KWD": 3}
PLAN = "employee,period,source,currency,fx,base,bonus,deduction,minutes,hourly,leave".split(
    ","
)
PAY = "employee,period,currency,base,bonus,ot,deduction,net,leave".split(",")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(s, places):
    require(
        bool(
            re.fullmatch(r"[0-9]{1,11}(?:\.[0-9]{1," + str(max(1, places)) + r"})?", s)
        )
        and (places or "." not in s),
        "Invalid numeric precision or range",
    )
    return int(D(s) * 10**places)


def parse(blob, period, plan=False, many=False):
    reader = csv.DictReader(
        io.StringIO(blob.decode("utf-8-sig"), newline=""), strict=True
    )
    fields = PLAN if plan else PAY
    require(sorted(reader.fieldnames or []) == sorted(fields), "Check CSV column names")
    values = {}
    for i, row in enumerate(reader, 2):
        try:
            require(
                i <= 50001 and None not in row and all(row.values()),
                "Incomplete row or row limit exceeded",
            )
            key = row.pop("employee")
            require(
                re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,47}", key)
                and row.pop("period") == period,
                "Invalid ID or period",
            )
            target = row["currency"]
            source = row.pop("source") if plan else target
            require(source in PRECISION and target in PRECISION, "Unsupported currency")
            if plan:
                fx = number(row["fx"], 6)
                require(
                    0 < fx <= 10**11 and (source != target or fx == 1000000),
                    "Invalid FX rate",
                )
                row.update(
                    fx=fx,
                    source_scale=10 ** PRECISION[source],
                    scale=10 ** PRECISION[target],
                )
                row["minutes"] = number(row["minutes"], 0)
                require(row["minutes"] <= 44640, "Invalid overtime minutes")
            for field in (
                ["base", "bonus", "deduction", "hourly"]
                if plan
                else ["base", "bonus", "ot", "deduction", "net"]
            ):
                row[field] = number(row[field], PRECISION[source])
            row["leave"] = number(row["leave"], 0)
            if many:
                values.setdefault(key, []).append(row)
            else:
                require(key not in values, "Ambiguous reference ID")
                values[key] = row
        except ValueError as e:
            raise ValueError(f"Row {i} — {e}") from None
    require(values, "Empty input")
    return values


def check(period, files, multiplier=150, variation=10, tolerance=0):
    require(
        100 <= multiplier <= 500 and 0 <= variation <= 1000 and 0 <= tolerance <= 100,
        "Invalid policy",
    )
    require(re.fullmatch(r"[1-9]\d{3}-(0[1-9]|1[012])", period), "Use YYYY-MM")
    prev = (date.fromisoformat(period + "-01") - timedelta(days=1)).isoformat()[:7]
    batch = dict(
        multiplier=multiplier,
        variation=variation,
        tolerance=tolerance,
        compare="parallel" in files,
    )
    for name in ("approved", "proposed", "previous", "parallel"):
        if name not in files:
            require(name in ("previous", "parallel"), "Missing required file")
            batch[name] = {}
            continue
        try:
            batch[name] = parse(
                files[name],
                prev if name == "previous" else period,
                name == "approved",
                name == "proposed",
            )
        except (csv.Error, UnicodeError):
            raise ValueError(name + " — malformed UTF-8 CSV") from None
        except ValueError as e:
            raise ValueError(name + " — " + str(e)) from None
    output = subprocess.run(
        [ENGINE],
        input=json.dumps(batch).encode(),
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=True,
        timeout=45,
    )
    items = json.loads(output.stdout)
    for f in items:
        places = PRECISION[f["currency"]] if f["unit"] == "money" else 0
        f["difference"] = f["actual"] - f["expected"]
        for key in ("actual", "expected", "difference"):
            f[key] = f"{D(f[key]) / 10**places:.{places}f}"
    return dict(
        period=period,
        employees=len(batch["approved"]),
        policy=[multiplier, variation, tolerance],
        sources=list(files),
        items=items,
    )


def sample(count=10000):
    """Independent decimal oracle. Each group of 1000 has nine affected employees."""
    buffers = {
        k: io.StringIO() for k in ("approved", "proposed", "previous", "parallel")
    }
    writers = {k: csv.writer(v) for k, v in buffers.items()}
    for k, w in writers.items():
        w.writerow(PLAN if k == "approved" else PAY)
    truth = Counter()
    for i in range(count):
        key = f"E{i + 1:05d}"
        c, rate = [
            ("USD", "1"),
            ("BDT", "120.125"),
            ("JPY", "149.56"),
            ("KWD", "0.3075"),
        ][i % 4]
        base = D(200000 + i * 37) / 100
        bonus = D(i % 12) * 10
        minutes = 15 * (1 + i % 50)
        leave = 4800 - i % 500
        hourly = D("23.75")
        ded = D(175)
        writers["approved"].writerow(
            [key, "2026-03", "USD", c, rate, base, bonus, ded, minutes, hourly, leave]
        )

        def fx(x):
            return (x * D(rate)).quantize(
                D(1).scaleb(-PRECISION[c]), rounding=ROUND_HALF_UP
            )

        a, b, o, d = map(fx, [base, bonus, hourly * minutes / 60 * D("1.5"), ded])

        def pay(month):
            return [key, month, c, a, b, o, d, a + b + o - d, leave]

        prior = pay("2026-02")
        ref = pay("2026-03")
        case = i % 1000
        if case == 8:
            prior[3] = a // 2
            prior[7] -= a - prior[3]
        writers["previous"].writerow(prior)
        writers["parallel"].writerow(ref)

        def mark(*rules):
            truth.update((key, r) for r in rules)

        if case == 0:
            mark("Missing payment")
            continue
        if case == 1:
            mark("Duplicate record")
            writers["proposed"].writerow(ref)
        if case in (2, 3, 4, 5):
            label, field = [
                ("Overtime", "overtime"),
                ("Bonus", "bonus"),
                ("Deduction", "deduction"),
                ("Base pay", "base"),
            ][case - 2]
            mark(label, "Net pay", "Parallel " + field, "Parallel net")
            if case == 2:
                o = 0
            elif case == 3:
                b += 7
            elif case == 4:
                d += 5
            else:
                a += 10
        if case == 6:
            leave += 60
            mark("Leave balance", "Parallel leave")
        result = pay("2026-03")
        if case == 7:
            result[7] += 1
            mark("Arithmetic", "Net pay", "Parallel net")
        if case == 8:
            mark("Salary variation")
        writers["proposed"].writerow(result)
    return {k: v.getvalue().encode() for k, v in buffers.items()}, truth


if __name__ == "__main__":
    folder = Path("examples")
    folder.mkdir(exist_ok=True)
    files, truth = sample()
    for name, data in files.items():
        (folder / (name + ".csv")).write_bytes(data)
    with (folder / "expected.csv").open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["employee", "rule"])
        w.writerows(truth.elements())
