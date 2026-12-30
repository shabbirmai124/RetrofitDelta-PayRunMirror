# Verification record

## Checks performed

| Component | Result | Scope |
| --- | --- | --- |
| Python and SQLite | 24 tests passed with native engine available | Model accuracy, uncertainty, invalid areas and files, site revisions, persistence, local request checks, notes, deletion, aggregate totals and web assets |
| PostgreSQL 16.2 | Earlier build passed 7 API tests. PostgreSQL was not rerun for this patch. | Temporary isolated database, including stale-write conflicts and cascading deletion |
| Rust | 3 unit tests passed and release binary built | Cold, hot and neutral weather features. The Python suite also compares Rust and NumPy matrices. |
| React and TypeScript | Production build passed | Strict type check, bundled JavaScript and static assets |
| Chromium | End-to-end workflow passed | Demo search, charts, low-confidence report, invalid scenario, CSV preview and import, Android JSON field note, revision exports, PDF generation and deletion |
| Responsive layout | Checked at 320, 390, 768, 1024 and 1440 CSS pixels | Report width and mobile navigation. Desktop and phone overview screenshots reviewed during development. |
| Kotlin | Source compilation and JVM field-note checks passed | Android API classpath, JSON round trip, invalid date, blank name and blank note. Example JSON came from the Kotlin test. |
| Tauri | Windows GNU target compiled and linked | Rust types, resources and configuration. No Windows executable was launched. |

Browser testing ran against the prebuilt web app with a temporary local database. The Python environment was tested with a clean dependency installation. The API tests currently emit a deprecation warning for the HTTPX test client. This affects test tooling. If replacing pinned dependencies, verify the Starlette test client compatibility again.

## Simulation experiment

Run `python validate.py` to reproduce this table. The script evaluates 6 building profiles × 20 seeds × 4 injected change levels. The same weather and noise draws are deliberately reused across change levels, so the 480 runs represent 120 distinct underlying histories.

| Injected change | Fitted | Rejected | Mean absolute error in percentage points | Known value within nominal 95% interval |
| --- | ---: | ---: | ---: | ---: |
| −10% | 116 | 4 | 0.687 | 97.4% |
| 0% | 116 | 4 | 0.687 | 97.4% |
| 15% | 116 | 4 | 0.687 | 97.4% |
| 30% | 116 | 4 | 0.687 | 97.4% |

A negative change means greater energy use. The calculated error equals 100 times the absolute difference between estimated and injected saved kWh divided by the adjusted baseline kWh. Each change is applied to the same underlying modeled load. The absolute prediction error stays the same, apart from meter rounding. In four histories per level the pre-upgrade features could not identify the post-upgrade conditions. The software declined to estimate those cases. Coverage and error only use fitted cases.

This controlled test checks implementation under a generator related to the fitted model. It does not establish field accuracy, calibrated coverage for real meters, independent certification or causal attribution. The demo's six known effects also fall inside their reported intervals.

## Remaining verification

The field app was packaged as a test-signed APK. Robolectric tests use a simulated Android framework. No physical device or full Android emulator was used. The Tauri window, Windows batch launcher and system print dialogs were not exercised on a Windows machine. The Linux Tauri build requires native development packages absent from the test environment. No live customer data, utility integration, multi-user deployment or long-running load test was used. Repeat tests in the intended operating environment and arrange independent engineering review before relying on a report.
