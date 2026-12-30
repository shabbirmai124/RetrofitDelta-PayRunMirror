# Measurement guide

## Meter boundary

Use one continuous monthly history per analysis. Record the same building area and electricity boundary before and after the upgrade. Enter the first full upgraded month. An installation period spanning multiple months can bias this model. The importer cannot exclude a commissioning gap. Resolve such periods with an engineer before analysis.

Every file must be UTF-8, comma separated, oldest first, with a header matching examples/harbor.csv. The web form accepts up to 200,000 bytes, 360 consecutive calendar months, at least 24 baseline months and at least one reporting month. Do not fill unknown values with zero.

| Column | Meaning |
| --- | --- |
| month | YYYY-MM, from 1900 through 2199 |
| kwh | Gross site electricity consumed, including solar used on site. With no storage, reconstruct as grid imports + generation − exports. |
| temp_c | Calendar month's mean outdoor temperature in °C |
| occupancy_pct | Comparable monthly occupancy percentage from 0 to 100 |
| hours | Total operating hours, at most 24 times days in the month |
| solar_kwh | Total on-site PV production. Use zero when absent. |
| rate_usd | Marginal charge per kWh in USD |
| kg_per_kwh | Emissions factor in kg CO₂e per kWh. Record its provenance separately. |

A reduction in grid purchases from new solar alone does not establish improved efficiency. Using the grid bill as gross load when PV is present would mix these effects. Monthly net billing ignores time-of-use pricing, storage dispatch, demand charges, export payments and fixed fees.

## Fitting

For each month let d be days, T mean temperature, o the occupancy fraction, h operating hours and θ = 2π(month number − 1)/12. The design vector is

    [d, d max(18−T,0), d max(T−22,0), d o, h, d sin(θ), d cos(θ)]

The fixed heating and cooling balance points are modeling choices. Degree days calculated from monthly means can miss changes within a month. The first column captures a daily base load. There is no separate intercept. Rust and NumPy implement the same design.

Given pre-upgrade matrix X, load y, and reporting matrix Z, SciPy computes the pseudoinverse P of X using relative tolerance 1e−9. The coefficient vector is Py. If the reporting rows are outside the estimable space of X, predictions are rejected. This can occur when the baseline contains no heating demand and the reporting period is cold. A reduced rank with estimable predictions produces a review flag. Individual overlapping coefficients lack a unique interpretation.

- Adjusted baseline in reporting month j = Z[j] Py
- Saved kWh = adjusted baseline − actual gross kWh
- Savings percentage = 100 × total saved / total adjusted baseline
- Estimated avoided cost = sum of monthly saved kWh × each month's rate
- Estimated avoided tonnes CO₂e = sum of saved kWh × grid factor / 1,000
- Estimated grid charge = max(0, gross kWh − solar kWh) × monthly rate
- Electricity use intensity (EUI) = latest 12 months of gross kWh / floor area in m². This may include pre-upgrade months for a newly upgraded site.

The portfolio aggregates building-months with available post-upgrade records. Different time coverage, building use and climates limit comparisons. A warning identifies variable coverage. Portfolio savings rates weight by adjusted baseline. No portfolio prediction interval is reported because cross-building dependence is unknown.

## Uncertainty

Let n be baseline months, r the rank of X, m reporting months, u the sum of reporting design rows and s the residual standard error. The two-sided cumulative prediction interval uses

    s = norm(y − X Py) / sqrt(n − r)
    half width = t(0.975, n − r) × s × sqrt(m + norm(u P)²)

This includes future residual variance and uncertainty in the common baseline fit. Adding individual interval widths would mishandle shared parameter uncertainty. Assumptions include stable relationships, accurate predictors and independent normal errors with constant variance. Serial correlation, meter changes, autocorrelated weather effects or missing covariates may invalidate coverage. This interval cannot quantify every source of uncertainty.

The last six baseline months are held out for a diagnostic fit. The holdout RMSE is divided by the mean of the entire baseline and expressed as a percentage. The final fit uses every baseline observation. A 15% diagnostic threshold and a range warning beyond 10% of observed span (minimum tolerance 0.01) are local screening rules. Neither is a regulatory pass criterion.

## Review checklist

- Match units, meter IDs, occupied area, weather source and calendar coverage to the project.
- Investigate shutdowns, renovations, fuel switching, occupancy changes and simultaneous projects. Adjusting for a change caused by the retrofit itself may remove part of its effect.
- Inspect the reporting interval, model warnings and maintenance findings. A reduction remains inconclusive if zero lies inside the interval.
- Retain invoices, tariff assumptions, PV records and an engineer's independent assessment before making a performance claim.
