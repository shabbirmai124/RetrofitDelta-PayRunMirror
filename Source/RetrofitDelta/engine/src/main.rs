// Batch design matrix for monthly energy models. One observation per line.
use std::io::{self, BufRead};
fn design([days, t, occupancy, hours, month]: [f64; 5]) -> [f64; 7] {
    let angle = (month - 1.0) * std::f64::consts::TAU / 12.0;
    [
        days,
        days * (18.0 - t).max(0.0),
        days * (t - 22.0).max(0.0),
        days * occupancy / 100.0,
        hours,
        days * angle.sin(),
        days * angle.cos(),
    ]
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    for line in io::stdin().lock().lines() {
        let row = line?
            .split_whitespace()
            .map(str::parse::<f64>)
            .collect::<Result<Vec<_>, _>>()?;
        let args: [f64; 5] = row.try_into().map_err(|_| "expected five fields")?;
        if !args.iter().all(|n| n.is_finite()) {
            return Err("nonfinite observation".into());
        }
        let out = design(args);
        println!("{}", out.map(|x| x.to_string()).join(" "));
    }
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn winter() {
        assert_eq!(
            design([31., 8., 50., 120., 1.]),
            [31., 310., 0., 15.5, 120., 0., 31.]
        );
    }
    #[test]
    fn summer() {
        let a = design([30., 30., 80., 212., 7.]);
        assert_eq!(a[2], 240.);
        assert_eq!(a[1], 0.);
        assert!(a[5].abs() < 1e-10);
    }
    #[test]
    fn neutral() {
        assert_eq!(&design([28., 20., 0., 0., 2.])[1..5], &[0.; 4]);
    }
}
