"""Generate per-rule and currency totals from a downloaded findings CSV."""

import sys

import duckdb


def totals(path):
    with duckdb.connect() as con:
        con.execute("SET threads=2")
        return con.execute(
            """SELECT currency,rule,unit,count(*) AS findings,
  sum(CASE WHEN unit='money' THEN CAST(difference AS DECIMAL(35,3)) END) AS signed_delta
  FROM read_csv(?,all_varchar=true,header=true) GROUP BY ALL ORDER BY 1,2""",
            [str(path)],
        ).fetchall()


if __name__ == "__main__":
    for row in totals(sys.argv[1]):
        print(*row, sep=" | ")
