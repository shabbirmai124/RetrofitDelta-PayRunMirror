# PayRunMirror • Windows package 1.1.3

Independent, local payroll verification for a single organization. Compare an approved roster with proposed payroll before authorizing a payment elsewhere. The app never changes pay, initiates transfers or makes employment decisions.

## Windows installer

Use the installer in the release bundle to run without a separate Python or Rust installation. It starts a local service automatically. Use the Account keys menu to find your local credentials. See START-HERE.txt in the release for details.

## First run from source

1. Extract the complete folder to a writable location. Install Python 3.12, stable Rust with Cargo and a native linker. Windows users need the MSVC C++ build tools and Windows SDK for the usual Rust MSVC toolchain. Use an internet connection for the first dependency installation.
2. Windows users can double-click Start-Windows.cmd with the Python launcher installed. Alternatively, open a terminal here and run `py -3.12 start.py` on Windows or `python3 start.py` on macOS/Linux. The launcher creates .venv and builds the Rust engine. The compiled React interface is included.
3. After startup, visit http://127.0.0.1:8787 in a browser. The terminal prints the location of accounts.json. By default it is under %USERPROFILE%\.payrunmirror on Windows or ~/.payrunmirror elsewhere. Open it locally and copy only the value for reviewer:analyst into the access key field. Never share the whole file.
4. Choose **Run 10,000-employee demo**. Expect 10,000 approved employees, 90 flagged employees and 240 findings. Search E00001 to inspect a missing payment. Open a row and record a decision. Sign out to switch roles.
5. For a clean test use **New run**, March 2026, examples/approved.csv and examples/parallel.csv as the proposed file. Leave both optional inputs empty. Sign out and use manager:lead to approve the clean verification with a note. Stop the server with Ctrl+C.

The app runs offline after setup with SQLite. Keep the server running while using the UI. No Node installation is needed unless editing the web source. If setup fails, check the Rust linker, Python version, dependency downloads and port 8787. To recreate an environment move .venv aside and rerun the launcher. Keep the private data folder separate.

## Review procedure

- **Reviewer** imports the files, compares the report with supporting evidence, records a reason and accepts a legitimate variance, requests a correction or reopens a finding. Accepted means the reviewer explicitly accepts the difference. Fix erroneous source files outside the app, then submit a fresh run. Existing results retain the original values.
- **Manager** checks source hashes, policy, history and findings. Approval requires every finding to be accepted and locks the report. A manager can permanently remove a run and its history through Delete run. Export evidence first if retention is required.
- **Employee** can see open run identifiers and submit a note for their configured ID. For demonstration use employee:E00001. Requests create findings and block approval. Employees cannot read reports or other submissions. Account provisioning and identity verification belong to the local administrator.
- Refresh before deciding. A conflicting edit is rejected. Full report downloads JSON with inputs' SHA-256 hashes, policy, findings and review history. CSV includes all findings independent of filters. Run `.venv/bin/python analytics.py path/to/export.csv` (Windows uses .venv\\Scripts\\python.exe) for DuckDB totals by currency, rule and unit. Never sum across rules for financial exposure. A single error can appear in multiple checks.

## Import contract

Use UTF-8 comma-separated CSV with one header row matching the examples. Up to 50,000 data rows and 12 MB per file. Supply complete, nonempty files. IDs are case sensitive, 1–48 ASCII letters, digits, dots, underscores or hyphens, starting with an alphanumeric. Preserve leading zeros. No names, bank accounts or tax IDs are required.

| File | Contents |
| --- | --- |
| approved | One row per employee in scope. source is contract currency, currency is payment currency, fx is payment units per source unit. Supply base, bonus, deduction and hourly in source units, approved overtime minutes and final leave balance in minutes. |
| proposed | One row per employee in payment currency. ot is overtime pay. net is the proposed total. Duplicate IDs are exceptions. |
| previous | Optional prior calendar month in proposed format. Compare base salary, identify currency changes and prior employees missing from the current roster. New employees without a prior row skip variation checks. |
| parallel | Optional current-period export from a second system in proposed format. Check each component, leave and net exactly, independent of tolerance. |
| expected | Demo answer key listing one employee and rule per finding. Do not upload. |

Use YYYY-MM periods and unsigned decimal input with no grouping symbols, exponents, blanks or negatives. The limit is 11 integer digits. FX allows six fractional places, must be positive and at most 100000, and must equal 1 within a currency. Rates come from approved inputs. No external rate feed is used. Minutes are whole numbers with overtime capped at 44640. JPY uses zero decimal places, KWD three, USD EUR GBP BDT INR CAD AUD CHF SGD AED PKR BRL ZAR CNY two.

Rust uses signed 128-bit integer arithmetic with fixed scales. Round each converted component half up to the payment currency precision. Overtime equals hourly × minutes / 60 × multiplier / 100 × FX, rounded once. Net equals rounded base + bonus + overtime − deduction. Arithmetic checks the proposal's own components independently. Differences are actual minus expected. Money tolerance is inclusive in minor units, 0–100. Salary variation flags an absolute change strictly above the configured percentage of prior base, including any increase from zero. Missing, duplicated or currency-incompatible rows skip ambiguous amount comparisons. A match flag uses 1 for expected match and 0 for mismatch.

## Architecture and configuration

React → FastAPI on loopback → validated normalized JSON over standard input → Rust engine → findings and audit records in SQLite or PostgreSQL. DuckDB reads exported findings. Raw CSV contents are not saved by the application, though multipart handling may use temporary files. The desktop client uses the same local service.

Set PM_HOME before launch for a dedicated private directory. Set PM_POSTGRES to a PostgreSQL connection URI for a dedicated empty database with table creation privileges. Keep credentials out of source control. An unset URI selects SQLite. Switching stores does not migrate data. Keep one organization per deployment. Configure separate role keys in accounts.json using reviewer:ID, manager:ID or employee:ID. Generate each key independently with Python secrets.token_urlsafe(32). Each configured key must be at least 32 printable ASCII characters, without leading or trailing spaces. Repeated account names and duplicate values are rejected. Replace or remove a key to revoke it. Keys are read per request.

This is a pilot for trusted machines. Use synthetic data until security and payroll owners validate the deployment. The local administrator can read all keys and records. Storage is not application-encrypted. Protect the account file, data directory, temporary storage, reports and backups with OS permissions and encryption. Do not expose the local HTTP port to a network. Retention is manual. Deletion does not erase backups or exported files. History is not tamper-proof against a database administrator. There is no enterprise SSO, automatic tax or labor-law interpretation, live provider connection, FX verification or independent validation of the approved roster. Map provider exports to the documented schema first. Negative adjustments, multiple contracts per ID, split payments and multiple overtime tiers require upstream normalization or extensions.

## Development

- Run `python start.py --test` for setup, release build, Rust and Python tests. Set PM_TEST_POSTGRES only to a disposable test database for the PostgreSQL workflow.
- Regenerate examples with `python payroll.py`. This replaces the example data. The demo uses Python Decimal independently of the Rust engine.
- Use Node 22+ and run `npm ci` then `npm run build` to type-check and rebuild static assets. Bundled dependency notices are in THIRD_PARTY.txt.
- For the optional browser test, stop the service first. In the activated environment install playwright then run `python -m playwright install chromium` and `python -m tests.browser`. CHROME can point to an existing Chromium executable.
- For the optional Tauri 2 shell install platform prerequisites (WebView2 and MSVC on Windows, Xcode tools on macOS, GTK3 and WebKitGTK 4.1 development libraries on Linux). Start the backend first, then in a second terminal run `cargo run --locked --release --manifest-path desktop/Cargo.toml`. This is a separate client build, with no bundled server or signed installer. Use the browser for downloads if your system webview does not accept blob downloads.
