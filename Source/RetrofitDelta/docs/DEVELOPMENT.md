# Development guide

Use a Python 3.12 virtual environment with `python -m pip install -r requirements.txt` and run commands from the project root. For local development, the production web files are already built. The FastAPI app serves these files and the API on one origin. No remote telemetry or external data feeds are configured.

## Data flow

    UTF-8 monthly CSV and building metadata
        → input checks and baseline / reporting split
        → Rust or NumPy feature matrix
        → SciPy least squares and prediction intervals
        → preview, then explicit save
        → SQLite or PostgreSQL revisions and field notes
        → DuckDB monthly aggregation
        → React dashboard and report exports

## Optional components

**React.** From frontend/ run `npm ci` and `npm run build` with Node.js 24 and npm. This type-checks the source, bundles it with esbuild and copies the font, favicon and license files into web/. Reload the browser after rebuilding. The application uses a single local server, so there is no separate frontend process.

**Rust.** Install a stable Rust toolchain. Run these commands from the project root.

```sh
cargo test --locked --manifest-path engine/Cargo.toml
cargo build --release --locked --manifest-path engine/Cargo.toml
```

Restart the Python application. It detects the release binary under engine/target/release and shows Rust + SciPy in the sidebar. If the executable is absent, NumPy supplies the same monthly matrix. The standalone engine has no crate dependencies. Its input is five whitespace-separated numbers per row, in order of days, temperature, occupied percentage, operating hours and month number. It emits seven space-separated floating-point predictors. SciPy fits the regression in both modes.

**PostgreSQL.** Use an empty, dedicated database. Install `python -m pip install -r requirements-postgres.txt`. Provide a PostgreSQL connection URI through the process environment variable DATABASE_URL before starting run.py. The application creates sites, revisions and observations tables with parameterized SQL. Grant the application user permission to create those tables. A local file path in DATABASE_URL selects SQLite. Existing data stays in the database where you entered it. Switching databases does not migrate records.

**Android.** The 1.1.3 pilot app ID is org.retrofitdelta.field.pilot. Its storage is shared with Pilot 1.1.2 and independent of Field 1.1.1. Open android/ as a Gradle project using Android Studio, a local Gradle 8.11.1 installation, JDK 17 and Android SDK 35. Sync the project. Run the app module on Android 8.0 or later, or run `gradle :app:assembleDebug` inside android/ with ANDROID_HOME set. Build tools and a Gradle distribution are external prerequisites. The ZIP contains Kotlin source and Gradle configuration. The release includes a separately test-signed APK. Signing keys and a Gradle wrapper are excluded.

Enter the exact building name used by the web app. One local draft is retained when leaving the activity. The Saved visits screen also preserves explicitly saved visits. Export each completed visit with the system file picker before clearing the draft. Transfer the JSON file privately to the computer, open the matching building, choose Record inspection, select the file, review its fields and save. The application checks the name. If buildings have identical names, verify the city yourself. There is no background sync or network permission.

**Desktop in development mode.** The optional Tauri 2 shell connects to an existing server at http://127.0.0.1:8765/. First start `python run.py`. In another terminal, with Rust and the native Tauri prerequisites installed, run `cargo run --locked --manifest-path desktop/Cargo.toml`. Windows requires a working native C++ toolchain and WebView2. Linux requires GTK, GLib and WebKitGTK 4.1 development packages. The installed version starts its packaged Python service automatically. In source mode the server starts separately. Use the normal browser for printing and downloading if the system webview lacks those functions.

## Local HTTP API

Send JSON bodies with Content-Type application/json. For POST, PUT and DELETE supply the header X-Retrofit with value 1. Requests with an unrelated Origin or Host are rejected. These checks do not provide authentication.

| Method and path | Result |
| --- | --- |
| GET /api/portfolio?demo=true | Demo sites, field notes, monthly aggregate, configured engines |
| GET /api/portfolio?demo=false | User-imported sites only |
| GET /api/template.csv | Example file with the required header |
| POST /api/preview | Validate an upload and return a model without storing it |
| POST /api/sites | Create an imported building, returning its ID and revision |
| PUT /api/sites/{id}?rev=1 | Submit full replacement data against the current revision |
| DELETE /api/sites/{id}?rev=1 | Delete a user building and associated history |
| POST /api/sites/{id}/notes | Append a field observation |
| GET /api/sites/{id}/readings.csv?rev=1 | CSV for a particular revision |
| GET /api/sites/{id}/report?rev=1 | Model inputs, predictions and diagnostics for that revision |
| GET /openapi.json | Machine-readable API specification |

The upload body contains name, city, kind, measure, area, upgrade and csv. Send the CSV as a JSON string. For a field note use the example JSON without the building field, because the site ID is in the route. Omitting rev on a download uses the latest record. Stale edits and attempts to change demo readings return HTTP 409. Validation failures return 422.

## Generate and test

```sh
python simulate.py --building 1 --percent 15 --seed 42 --output sample.csv
python validate.py
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
python -m playwright install chromium
python tests/browser.py
```

The simulation command refuses to overwrite an existing file. Test databases default to temporary SQLite files. To repeat the API checks on PostgreSQL, install the PostgreSQL dependencies and set TEST_PG to an **empty disposable database**. Tests create and delete records. The browser suite starts an isolated local server. Set CHROMIUM to an existing executable if using a system browser. The Rust equivalence test skips when the engine has not been built.

## Extending the MVP

For a shared deployment, design accounts, tenant isolation, access controls, backups, secure hosting, data retention, audit logs and review workflows before collecting customer records. To support another currency, introduce explicit currency codes and conversion rules before aggregating costs. For live feeds, record meter definitions, time zones, licensing, source versions and missing-value policies. No third-party research datasets are redistributed here.
