# Verification notes

The synthetic fixture covers 10,000 employee IDs across February and March 2026, including four payment currencies, prior-period data and a parallel March run. The Python generator uses Decimal and a deterministic error schedule. Rust computes the payable components independently.

| Check | Observed result |
| --- | --- |
| Injected employee and rule pairs | 240 expected, 240 matched, 0 extra, 0 missed |
| Unique employees flagged | 90 |
| Clean parallel file as proposal without history | 0 findings |
| Rust rounding unit test | Passed |
| Python suite | 13 passed with SQLite. Earlier PostgreSQL workflow checks were not repeated for this patch. |
| Web | TypeScript build and Chromium workflow passed |

9 cases per 1,000 employees include omission, duplication, zero overtime, incorrect bonus, deduction, base, leave, arithmetic and a historical salary variation. Several findings can describe a single case. Additional tests exercise malformed data, precision, history-only employees, unsupported comparisons, policy tolerance, net-neutral changes, stale edits, strict review indices, subsecond ordering, role enforcement, deletion and locking.

The browser test signs in, runs the demo, locates E00001, accepts a synthetic variance, exports a CSV, verifies the DuckDB count and imports all four files at a narrow viewport. It also tries selected empty optional files and verifies a clean comparison with both optional inputs left blank. Testing used Linux with Python 3.12. Native Windows runtime, real provider exports, security certification, sustained multi-user load and statutory compliance have not been tested. The scenario counts provide no estimate of accuracy on unseen production payrolls.

The FastAPI test client may print a Starlette deprecation warning for httpx. The pinned version completed the suite. Review test transport support before upgrading.

The desktop executable was cross-compiled and linked for x86_64-pc-windows-gnu. The installer was extracted and verified on Linux. See the release test report for scope.
