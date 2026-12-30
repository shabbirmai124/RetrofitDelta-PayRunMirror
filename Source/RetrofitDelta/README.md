# RetrofitDelta

Estimate how much electricity a building would have used without an upgrade, compare that prediction with metered consumption and review uncertainty. This is a local, single-user MVP for testing data and methods. Six fictional buildings are included. No API keys, GPU, paid services or account are required.

## Installed Windows version

Use the Windows installer in the release bundle for a self-contained setup. This README describes the source workflow. The packaged desktop version starts its own service on a private loopback port and stores data in the Windows profile. See START-HERE.txt at the ZIP root.

## Run the source version on Windows

1. Install 64-bit Python 3.12 with pip and the Python launcher. Extract the entire ZIP into a writable folder.
2. Double-click **start.bat**. The first launch creates a private Python environment and downloads the pinned direct dependencies from PyPI. Keep the terminal open.
3. The browser opens at http://127.0.0.1:8765/ once the application starts. Use Ctrl+C in the terminal to stop it.

On Linux or macOS, install Python 3.12 with venv support and run `sh start.sh` from this folder. The React production bundle is included. You can leave Node, Rust, Android Studio and PostgreSQL uninstalled for the web app.

For manual setup on Windows, open PowerShell in the extracted folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py --open
```

On Linux and macOS the same steps use `python3 -m venv .venv` followed by `.venv/bin/python` in place of the Windows executable. If port 8765 is busy, run `python run.py --port 8800 --open` with the virtual environment active. Opening web/index.html directly bypasses the application server and will not work.

## Try the complete workflow

1. On **Overview**, switch between usage and savings. Open **Monthly data** for numeric values. Select **Linden House** for a deliberately inconclusive estimate.
2. Choose **Import building**. Try the following example, with **examples/harbor.csv** as the file. Set the first upgraded month to January 2025 (2025-01).

| Field | Example |
| --- | --- |
| Building name | Harbor Point |
| City | Seattle |
| Building type | Office |
| Upgrade description | Heat pump upgrade |
| Floor area | 11600 m² |

3. Select **Check readings**. Expect approximately 311,490 kWh of modeled savings and a 95% prediction interval of 277,923 to 345,056 kWh. The synthetic generator injected 311,736 kWh. Save to **My buildings**. Imported copies stay separate from demo data. Set the workspace selector to **My buildings** again after reloading.
4. Open **Record inspection**. Choose **examples/inspection.json** or enter a visit manually. Check the building and save. Field notes belong to the building across revisions.
5. Use **Scenarios** to vary costs and expected reductions. Open **Reports** to print or save a PDF through the browser. The CSV and JSON downloads follow the selected revision. The visible report and print view always show the current revision. JSON contains meter data and model results. The printed report includes field notes.
6. **Update readings** accepts a complete replacement history, including the original baseline. The app keeps the previous revision. Deleting an imported site also deletes its revisions and field notes after confirmation.

## Data and privacy

The web server binds to loopback. Each run uses **data/workspace.sqlite** unless DATABASE_URL is set. Stop the server before copying the SQLite file to a protected backup. Removing the project folder will remove its local data. Protect device access, the database and exports. There is no user authentication, role management or built-in encryption. Use authorized records only. Do not expose the service publicly.

Inputs are monthly electricity, weather, operations, rates, solar generation and grid factors supplied by the operator. Live meter and weather feeds, automated bill OCR, tariff engines, certification and engineering sign-off are outside this build. All monetary figures use USD. The dashboard estimates energy and cost effects under the assumptions in [the measurement guide](docs/MEASUREMENT.md).

## Project map

| Path | Purpose |
| --- | --- |
| run.py, start.bat, start.sh | Local server and first-run launchers |
| retrofit/ | FastAPI endpoints, storage, CSV validation, model and simulation |
| engine/ | Optional Rust monthly design matrix with parity tests |
| frontend/ | React and TypeScript source, dependency lock and build script |
| web/ | Prebuilt app, local font, icon and distribution notices |
| android/ | Kotlin offline field-note app for Android |
| desktop/ | Optional Tauri window for an already running local server |
| simulate.py, validate.py | Reproducible data generation and validation against known effects |
| examples/, tests/ | Example inputs, model, storage, API, field-note and browser checks |
| docs/ | Model equations, engineering limits, build and test instructions |

See [Development and API](docs/DEVELOPMENT.md) and [Test record](docs/TESTING.md) for optional integrations and verification limits.
