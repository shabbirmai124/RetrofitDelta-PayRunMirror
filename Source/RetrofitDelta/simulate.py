"""Generate a synthetic CSV and print the corresponding ground truth."""

import argparse
from pathlib import Path

from retrofit.demo import SITES, simulate
from retrofit.model import analyze, parse_csv


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--building", type=int, choices=range(1, len(SITES) + 1), default=1)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument(
        "--percent", type=float, help="Injected change, from -50 to 70 percent"
    )
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.percent is not None and not -50 <= args.percent <= 70:
        p.error("Choose a value between -50 and 70.")
    data, truth = simulate(
        args.building - 1,
        None if args.percent is None else args.percent / 100,
        args.seed,
    )
    raw = data.pop("csv")
    if args.output:
        if args.output.exists():
            p.error("The output file already exists.")
        with args.output.open("x", encoding="utf-8", newline="") as out:
            out.write(raw)
    for name, value in data.items():
        print(f"{name:12} {value}")
    print(f"Known reduction    {truth:,.1f} kWh")
    try:
        result = analyze(parse_csv(raw), data["upgrade"], data["area"])
    except ValueError as exc:
        print(f"No estimate available. {exc}")
        return
    print(f"Estimated          {result['saved']:,.1f} kWh")
    print(f"95% interval       [{result['low']:,.1f}, {result['high']:,.1f}] kWh")


if __name__ == "__main__":
    main()
