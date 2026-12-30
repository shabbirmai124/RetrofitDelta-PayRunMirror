// Amounts are in currency minor units. FX is quoted in millionths.
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
type Money = i128;
#[derive(Deserialize)]
struct Plan {
    base: Money,
    bonus: Money,
    deduction: Money,
    minutes: Money,
    hourly: Money,
    leave: Money,
    fx: Money,
    source_scale: Money,
    currency: String,
    scale: Money,
}
#[derive(Deserialize, Clone, PartialEq)]
struct ResultRow {
    currency: String,
    base: Money,
    bonus: Money,
    ot: Money,
    deduction: Money,
    net: Money,
    leave: Money,
}
#[derive(Deserialize)]
struct Batch {
    approved: BTreeMap<String, Plan>,
    proposed: BTreeMap<String, Vec<ResultRow>>,
    previous: BTreeMap<String, ResultRow>,
    parallel: BTreeMap<String, ResultRow>,
    compare: bool,
    multiplier: Money,
    variation: Money,
    tolerance: Money,
}
#[derive(Serialize, Debug)]
struct Finding {
    employee: String,
    rule: String,
    currency: String,
    expected: Money,
    actual: Money,
    unit: String,
}
fn rounded(n: Money, d: Money) -> Money {
    n.signum() * ((n.abs() + d / 2) / d)
}
fn inspect(mut b: Batch) -> Vec<Finding> {
    let mut out = Vec::new();
    let known: std::collections::BTreeSet<_> = b.approved.keys().cloned().collect();
    for (id, p) in b.approved {
        let mut flag = |rule: &str, expected, actual, unit: &str| {
            out.push(Finding {
                employee: id.clone(),
                rule: rule.into(),
                currency: p.currency.clone(),
                expected,
                actual,
                unit: unit.into(),
            })
        };
        let convert =
            |n: Money, d: Money| rounded(n * p.fx * p.scale, d * 1000000 * p.source_scale);
        let base = convert(p.base, 1);
        let bonus = convert(p.bonus, 1);
        let ot = convert(p.minutes * p.hourly * b.multiplier, 6000);
        let ded = convert(p.deduction, 1);
        let net = base + bonus + ot - ded;
        let Some(rows) = b.proposed.remove(&id) else {
            flag("Missing payment", net, 0, "money");
            continue;
        };
        if rows.len() != 1 {
            flag("Duplicate record", 1, rows.len() as Money, "count");
            continue;
        }
        let r = &rows[0];
        if r.currency != p.currency {
            flag(
                &format!("Currency mismatch ({})", r.currency),
                1,
                0,
                "match",
            );
            continue;
        }
        for (name, a, z) in [
            ("Base pay", base, r.base),
            ("Bonus", bonus, r.bonus),
            ("Overtime", ot, r.ot),
            ("Deduction", ded, r.deduction),
            ("Net pay", net, r.net),
            ("Arithmetic", r.base + r.bonus + r.ot - r.deduction, r.net),
        ] {
            if (a - z).abs() > b.tolerance {
                flag(name, a, z, "money")
            }
        }
        if p.leave != r.leave {
            flag("Leave balance", p.leave, r.leave, "minutes")
        }
        if let Some(old) = b.previous.get(&id) {
            if old.currency != r.currency {
                flag("Prior currency changed", 1, 0, "match")
            } else if (old.base - r.base).abs() * 100 > old.base * b.variation {
                flag("Salary variation", old.base, r.base, "money")
            }
        }
        if b.compare {
            match b.parallel.remove(&id) {
                None => flag("Missing parallel record", 1, 0, "count"),
                Some(x) if x.currency != r.currency => {
                    flag("Parallel currency mismatch", 1, 0, "match")
                }
                Some(x) => {
                    for (field, a, z) in [
                        ("base", x.base, r.base),
                        ("bonus", x.bonus, r.bonus),
                        ("overtime", x.ot, r.ot),
                        ("deduction", x.deduction, r.deduction),
                        ("net", x.net, r.net),
                        ("leave", x.leave, r.leave),
                    ] {
                        if a != z {
                            flag(
                                &format!("Parallel {}", field),
                                a,
                                z,
                                if field == "leave" { "minutes" } else { "money" },
                            )
                        }
                    }
                }
            }
        }
    }
    for (id, row) in b.previous {
        if !known.contains(&id) {
            out.push(Finding {
                employee: id,
                rule: "Prior employee absent from roster".into(),
                currency: row.currency,
                expected: 1,
                actual: 0,
                unit: "count".into(),
            });
        }
    }
    for (id, rows) in b.proposed {
        out.push(Finding {
            employee: id,
            rule: "Unapproved employee".into(),
            currency: rows[0].currency.clone(),
            expected: 0,
            actual: rows.len() as Money,
            unit: "count".into(),
        });
    }
    for (id, r) in b.parallel {
        if !known.contains(&id) {
            out.push(Finding {
                employee: id,
                rule: "Unmatched parallel record".into(),
                currency: r.currency,
                expected: 0,
                actual: 1,
                unit: "count".into(),
            })
        }
    }
    out
}
fn main() {
    let b = serde_json::from_reader(std::io::stdin().lock()).expect("invalid normalized input");
    serde_json::to_writer(std::io::stdout().lock(), &inspect(b)).unwrap();
}
#[test]
fn rounding() {
    assert_eq!(rounded(15, 10), 2);
    assert_eq!(rounded(-15, 10), -2);
    assert_eq!(rounded(14, 10), 1);
}
