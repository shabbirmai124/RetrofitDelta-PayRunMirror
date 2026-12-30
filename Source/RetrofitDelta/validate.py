"""Sensitivity check against known savings under the project's synthetic generator."""

from statistics import mean

from retrofit.demo import SITES, simulate
from retrofit.model import analyze, parse_csv


def validate():
    print("Change | Fitted | Rejected | Mean absolute error (pp) | Coverage")
    for change in [-0.10, 0, 0.15, 0.30]:
        errors = []
        covered = []
        rejected = 0
        for seed in range(100, 300, 10):
            for i in range(len(SITES)):
                data, truth = simulate(i, change, seed)
                try:
                    result = analyze(
                        parse_csv(data["csv"]), data["upgrade"], data["area"]
                    )
                except ValueError as exc:
                    if "cannot distinguish" not in str(exc):
                        raise
                    rejected += 1
                    continue
                error = 100 * (result["saved"] - truth) / result["expected"]
                errors.append(abs(error))
                covered.append(result["low"] <= truth <= result["high"])
        print(
            f"{change:6.0%} | {len(errors):6} | {rejected:8} | {mean(errors):24.3f} | {mean(covered):7.1%}"
        )


if __name__ == "__main__":
    validate()
