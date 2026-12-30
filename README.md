# RetrofitDelta & PayRunMirror

**Illustrated user guide** · Windows 1.1.3 · Android Field Pilot 1.1.3 · 30 December 2026

Use **RetrofitDelta** to compare a building’s electricity use before and after an upgrade. Use **RetrofitDelta Field** to document a site visit on Android. Use **PayRunMirror** to check a proposed payroll against approved records. The two desktop apps work independently. See [how the apps are built](#how-the-apps-are-built) for the programming languages, diagrams and worked calculations.

> **Start here.** Extract the whole ZIP. Open [README.html](README.html) in a browser for the illustrated guide, or keep reading here. The examples use fictional records. The Windows installers are unsigned and the APK uses a test certificate. Testing on a Windows PC and a physical Android device remains open.

[Android phone check](#run-the-phone-check-first) · [Install](#installation) · [Languages and architecture](#how-the-apps-are-built) · [Energy walkthrough](#energy-walkthrough) · [Field visits](#field-visits) · [Payroll walkthrough](#payroll-walkthrough) · [Data formats](#data-formats) · [Backups](#backups) · [Testing](#testing) · [Troubleshooting](#troubleshooting) · [Source code](#source-code)

![RetrofitDelta overview with six simulated buildings, monthly consumption and a savings comparison](docs/images/portfolio.png)

*The demo portfolio shows six different buildings. Select a building to see its individual savings interval. Desktop images in this guide come from the included web interfaces running locally in Chromium.*

## Source maintenance and verification

The source maintenance branch removes the RetrofitDelta local server's dependency on global command-line options. This change applies to source execution; the bundled Windows installers and Android APK have not been rebuilt or revalidated for this change.

Before distributing a new release, run the Python, Rust, frontend and device checks described in the testing section, rebuild the affected packages, and regenerate their SHA-256 checksums. Do not treat a source commit as a verified binary release.

## Installation

### Choose the application

| What you want to do | Open this file after extracting | Device |
| --- | --- | --- |
| Analyze building energy | `Windows\RetrofitDelta-Setup-x64.exe` | Windows 10 or 11, Intel or AMD x64 |
| Check payroll | `Windows\PayRunMirror-Setup-x64.exe` | Windows 10 or 11, Intel or AMD x64 |
| Record an inspection | `Android\RetrofitDelta-Field.apk` | Android 8.0 or later |

**No separate Python, Rust or Node.js installation is required for these packages.** Each Windows installer includes its own runtime, calculation engine and local web interface. The native window uses Microsoft Edge WebView2. A browser shortcut is included. The APK is the field companion for RetrofitDelta. There is no payroll APK in this bundle.

### Set up Windows

1. Right-click the ZIP, choose **Extract All** and select a writable folder with a short path. Keep the folders together so screenshots, examples and verification scripts remain available.
2. For an upgrade, close the running apps and [back up their data](#backups). Check the package hashes before installation. Follow your organization’s controls for unsigned software.
3. Open the chosen installer in **Windows** and complete the wizard. It installs for the current user under `%LOCALAPPDATA%\Programs\<app name>`. Repeat for the second app if needed.
4. Start the app from the Start menu. A local service starts automatically. Allow up to two minutes for initialization. The installed edition chooses its own port.
5. If the native window cannot open or downloads fail, use **RetrofitDelta in browser** or **PayRunMirror in browser**. Keep the small control dialog open while working. Click **OK** when finished to stop that session.

### Check a package before opening it

From the extracted folder, open PowerShell and run the following read-only commands.

```powershell
Get-FileHash .\Windows\RetrofitDelta-Setup-x64.exe -Algorithm SHA256
Get-FileHash .\Windows\PayRunMirror-Setup-x64.exe -Algorithm SHA256
Get-FileHash .\Android\RetrofitDelta-Field.apk -Algorithm SHA256
```

Compare each result with the matching path in [SHA256SUMS.txt](SHA256SUMS.txt). Stop if a value differs. Matching hashes check integrity against the supplied list. They do not authenticate a publisher.

## How the apps are built

**The desktop apps use TypeScript, Python and Rust. The Android field app uses Kotlin.** The examples below trace a meter reading, a missing payroll entry and a site visit through the actual source files. Open any linked code file in a text editor to follow the implementation.

### Languages and tools

| Language or file type | What it does | Where to start |
| --- | --- | --- |
| TypeScript and TSX | Define the React screens, collect form input, fetch local data and render results | [Energy interface](Source/RetrofitDelta/frontend/src/main.tsx) and [payroll interface](Source/PayRunMirror/web/app.tsx) |
| JavaScript | Runs the compiled frontend in a browser or WebView2. The energy build script also runs under Node.js. | [Build script](Source/RetrofitDelta/frontend/build.mjs) |
| HTML and CSS | Provide the document structure, layout, responsive controls and print styles | [Energy styles](Source/RetrofitDelta/frontend/src/styles.css) and [payroll styles](Source/PayRunMirror/web/app.css) |
| Python | Validates input, serves local APIs with FastAPI, coordinates calculations and saves records. SciPy fits the energy model. | [Energy API](Source/RetrofitDelta/retrofit/api.py) and [payroll service](Source/PayRunMirror/server.py) |
| Rust | Calculates energy features and payroll differences. Two separate Rust programs use Tauri to host the desktop windows. | [Energy engine](Source/RetrofitDelta/engine/src/main.rs) and [payroll engine](Source/PayRunMirror/src/main.rs) |
| Kotlin | Creates the Android activity, validates field notes, stores visits and exports JSON | [MainActivity.kt](Source/RetrofitDelta/android/app/src/main/java/org/retrofitdelta/field/MainActivity.kt) and [FieldNote.kt](Source/RetrofitDelta/android/app/src/main/java/org/retrofitdelta/field/FieldNote.kt) |
| SQL | Creates tables and queries data. SQLite stores local records. DuckDB computes grouped summaries. Optional source configurations support PostgreSQL. | [Building storage](Source/RetrofitDelta/retrofit/storage.py) and [payroll totals](Source/PayRunMirror/analytics.py) |
| NSIS, Windows batch and shell scripts | Build the Windows installers and launch setup or verification tasks | [Installer definition](Source/packaging/setup.nsi), [Windows source launcher](Source/RetrofitDelta/start.bat) and [Unix source launcher](Source/RetrofitDelta/start.sh) |
| XML, Gradle Kotlin DSL, TOML and JSON | Declare Android resources, build settings, Rust dependencies and app configuration | [Android manifest](Source/RetrofitDelta/android/app/src/main/AndroidManifest.xml), [Gradle module](Source/RetrofitDelta/android/app/build.gradle.kts) and [desktop crate](Source/PayRunMirror/desktop/Cargo.toml) |

**React, FastAPI and Tauri are frameworks.** SciPy and NumPy are numerical libraries. SQLite, DuckDB and PostgreSQL are databases. CSV and JSON are data formats. The applications use statistical models and explicit comparison rules without a trained AI model or GPU.

### Building each Windows installer

![Windows build diagram showing the frontend, Rust executables and Python runtime packaged by NSIS](docs/images/windows-build.png)

1. The frontend build checks TypeScript, then esbuild bundles the React interface into browser assets. RetrofitDelta serves files from `web`. PayRunMirror serves them from `static`.
2. Cargo compiles each calculation engine and the corresponding Tauri desktop shell. The engine performs the numerical work. The shell starts the service and displays the interface.
3. The [staging script](Source/packaging/stage.py) collects the matching frontend, backend, examples, Windows x64 Python runtime, package dependencies, Rust binaries, icon and WebView2 loader in one folder per product.
4. [make_installer.py](Source/packaging/make_installer.py) fills the NSIS template and runs `makensis`. The installer writes files, creates shortcuts and registers an uninstaller for the current user.
5. At launch, [service.py](Source/packaging/service.py) binds to `127.0.0.1` on an available port. When it is ready, the [desktop shell](Source/RetrofitDelta/desktop/src/main.rs) opens the local page. Closing the launcher closes its pipe and signals the service to stop.

The application folder contains code and runtimes. User records live separately under the Windows profile. That separation lets you replace program files while preserving a test database. Always make a backup before an upgrade.

### From 36 monthly readings to a savings estimate

![Harbor Point data flow from baseline and reporting months through Rust, SciPy and the savings estimate](docs/images/energy-model.png)

**Follow one row.** In [harbor.csv](Source/RetrofitDelta/examples/harbor.csv), January 2023 has 31 days, an average temperature of 2.55 °C, occupancy of 69.54% and 291.9 operating hours. The Rust engine produces seven numbers for that row. Three of them are shown below.

| Feature | Calculation | January value |
| --- | --- | --- |
| Heating degree-days | 31 × max(18 − 2.55, 0) | 478.95 |
| Cooling degree-days | 31 × max(2.55 − 22, 0) | 0 |
| Occupancy-weighted days | 31 × 69.54 ÷ 100 | 21.5574 |

The other four inputs are days, operating hours and two seasonal sine and cosine terms. [model.py](Source/RetrofitDelta/retrofit/model.py) fits coefficients to pre-upgrade electricity readings. Only the reporting conditions are used to predict the baseline for each later month. The actual reporting load is then subtracted.

The [API](Source/RetrofitDelta/retrofit/api.py) returns a preview without saving a building. Saving writes a building record to SQLite. A later update checks the revision number before replacing the record. DuckDB groups the monthly results for the portfolio. The current report shows the cumulative prediction interval because the monthly predictions share the same fitted coefficients.

### From a payroll row to a finding

![PayRunMirror calculation for E00001, who is present in the approved roster but absent from the proposed file](docs/images/payroll-check.png)

**Reproduce the missing-payment example.** Search the supplied [approved roster](Source/PayRunMirror/examples/approved.csv) for `E00001`. The source and payment currency are both USD, so FX is 1. The roster gives a base of $2,000, no bonus, a deduction of $175 and 15 overtime minutes at $23.75 per hour.

1. [payroll.py](Source/PayRunMirror/payroll.py) checks the period, column names, employee ID, currency and numeric precision. It converts monetary values to scaled integers and sends a JSON batch to the Rust engine through standard input.
2. Overtime is `23.75 × 15 ÷ 60 × 1.5 = 8.90625`. The engine rounds half up once to **$8.91**. Expected net pay is `2000 + 8.91 − 175 = 1833.91`.
3. No matching row appears in the [proposed file](Source/PayRunMirror/examples/proposed.csv). The engine returns **Missing payment**. The displayed difference is actual minus expected, or **−$1,833.91**.
4. The server records the comparison, input hashes and review history. Role checks separate review from approval. A version check rejects a stale decision so it cannot overwrite a newer review.

A missing row is a discrepancy in the supplied export. Verify the roster, period and source system before concluding that an employee was unpaid.

### From Kotlin to an Android visit

![Android build diagram showing Kotlin, XML resources, APK signing and manual transfer of a JSON note](docs/images/field-build.png)

The field app builds its form in Kotlin. Android XML declares the activity, theme and icon. The supplied test build uses the Kotlin compiler, D8 for Android bytecode, AAPT2 for resources, zipalign and apksigner. The included Gradle module provides an alternative development build through Android Studio.

`MainActivity.kt` keeps drafts and saved visits in separate private preference stores. `FieldNote.kt` checks the date, lengths, equipment category and status, then serializes six fields. The desktop [inspection form](Source/RetrofitDelta/frontend/src/forms.tsx) checks the incoming building name and validates the note before replacing your draft. Only **Save inspection** writes the visit to the desktop database.

The app has no internet permission. The JSON file is the handoff between devices. The private signing key is excluded, so a locally signed development APK may require a separate test device or an uninstall after exporting visits.

### Rebuild and verify changes

Use a disposable checkout and run commands from the stated project folder. These are **development steps**. The desktop installers work without system-wide Python or Rust installations.

| Task | Working directory | Commands or guide |
| --- | --- | --- |
| Rebuild energy UI | `Source/RetrofitDelta/frontend` | With Node.js 24, run `npm ci` then `npm run build` |
| Rebuild payroll UI | `Source/PayRunMirror` | With Node.js 22 or newer, run `npm ci` then `npm run build` |
| Test and build either Rust engine | `Source/RetrofitDelta/engine` or `Source/PayRunMirror` | Run `cargo test --locked` then `cargo build --release --locked` |
| Run Python checks | Each app's source root, in its own virtual environment | Install the requirements, build the Rust engine, then run `python -m unittest discover -s tests -v` |
| Check the web interfaces | Each app's source root | Install Playwright and Chromium. Run `python tests/browser.py` for energy or `python -m tests.browser` for payroll. |
| Build the Android app | `Source/RetrofitDelta/android` | Use JDK 17, SDK 35 and Gradle 8.11.1. Run `gradle :app:testDebugUnitTest :app:assembleDebug`. |
| Package the Windows applications | `Source` | Follow [the complete toolchain and staging commands](Source/packaging/BUILD.md). Recreate the installer after any runtime or frontend change. |

For Python setup, RetrofitDelta’s [test requirements](Source/RetrofitDelta/requirements-test.txt) include its runtime dependencies. PayRunMirror uses [requirements.txt](Source/PayRunMirror/requirements.txt). Install Playwright separately for its browser test. Keep the service stopped before running browser tests. Run `python -m playwright install chromium` if your environment does not already have a configured Chromium executable.

After rebuilding, extract each setup into a clean folder, compare the installed payload with the stage and refresh the release hashes. A previous release’s checksum list cannot validate your new build.



## Energy walkthrough

### Explore the six-building demo

1. Open **RetrofitDelta** and select **Demo portfolio**. On **Overview**, compare the solid actual-use line with the dashed adjusted baseline.
2. Switch from **Usage** to **Savings**. Open **Monthly data** for the values behind the chart.
3. Search for **Linden House** and open its report. Its interval includes zero, so the data do not establish a reduction. Compare that result with **Harbor Point**.
4. Switch to **My buildings** before importing. The demo and your saved buildings appear in separate workspaces.

### Import the Harbor Point example

Choose **Import building**, select [harbor.csv](Source/RetrofitDelta/examples/harbor.csv) from `Source\RetrofitDelta\examples` and enter the following values.

| Field | Value |
| --- | --- |
| Building name | Harbor Point |
| City | Seattle |
| Building type | Office |
| Upgrade description | Heat pump upgrade |
| Floor area | 11600 m² |
| First upgraded month | January 2025, entered as `2025-01` |

Select **Check readings** before saving. The file contains 24 baseline months from January 2023 through December 2024 and 12 reporting months in 2025.

![Harbor Point import preview with the estimated savings, interval and operating schedule warning](docs/images/import.png)

*Check the warning below the estimate. Some reporting hours extend beyond the baseline range. For a real project, investigate whether a schedule change or a data entry error explains the difference.*

Choose **Save building**. The report should show **Revision 1**. If the building appears to be missing after a restart, select **My buildings** again.

### Read the energy report

![Harbor Point report showing 311.5 MWh saved and a 95 percent prediction interval](docs/images/report.png)

| Result for the supplied CSV | How to interpret it |
| --- | --- |
| 311,490 kWh, about 311.5 MWh | Estimated electricity saved over the reporting period |
| 22.0% | Saved energy divided by the adjusted baseline |
| 277,923 to 345,056 kWh | Model-based 95% prediction interval for cumulative savings |
| 311,736 kWh | Known reduction injected into the simulated data |
| About 246 kWh | Absolute difference between the estimate and the injected reduction |

The model uses pre-upgrade consumption to estimate what the building would have used under the reporting period’s weather, occupancy, operating hours and seasonal conditions. Subtracting measured gross use gives the savings estimate. A negative result means measured use exceeded the adjusted baseline.

**Check the interval before making a claim.** An interval entirely above zero supports a reduction under the model assumptions. An interval crossing zero is inconclusive. A change in meter coverage, occupancy measurement or building use can bias the result. Refer to the [measurement guide](Source/RetrofitDelta/docs/MEASUREMENT.md) for the equations, diagnostics and engineering review checklist.

### Compare a proposed investment

Open **Scenarios** for Harbor Point. Try a project cost of **$25,000**, expected reduction of **12%**, energy rate of **$0.136/kWh** and annual extra upkeep of **$500**.

![Scenario form showing inputs, annual savings, simple payback and ten-year net savings](docs/images/scenario.png)

*The scenario uses the most recent 12 months of metered load. With the example values, the app displays about 1.4 years of simple payback. Change the reduction to zero to see the no-payback case.*

Annual net savings equal the projected kWh reduction multiplied by the rate, less extra upkeep. Simple payback divides the project cost by positive annual net savings. The ten-year result assumes constant rates and performance and excludes financing, taxes and discounting. A scenario is a projection. Use the report for measured historical performance.

### Save evidence and revisions

- **Print / PDF** uses the current report and includes field notes. Choose the browser’s PDF destination to save a copy.
- **CSV** and **Model JSON** follow the revision selected in the report. Changing the download revision leaves the visible report on the latest revision.
- **Update readings** takes the entire replacement history, including the baseline. The prior revision remains available. Notes belong to the building across revisions.
- **Delete building** permanently removes the imported building, revisions and field notes after confirmation. Export and back up first.

## Field visits

### Run the phone check first

**RetrofitDelta Field Pilot 1.1.3** uses the same Android package (`org.retrofitdelta.field.pilot`) and signing certificate as Pilot 1.1.2. Back up your visits first. Install over 1.1.2 without uninstalling it. Check your saved visits after the update. A physical upgrade still needs verification.

The older **Field 1.1.1** uses a different package and stores its visits separately. Keep it installed until you have exported its visits and verified the exports. The pilot cannot read that app’s private records.

1. Install `Android/RetrofitDelta-Field.apk` on a permitted Android 8 or newer test phone and open **RetrofitDelta Field Pilot**. No Windows installation, account, developer tools or USB debugging are required for this check.
2. Tap **Run device check** near the top of the form. Wait for a summary of six local checks. They use a synthetic visit in memory, a temporary private file and a separate preferences store.
3. Tap **Save report** and choose a location in the system picker. Look for `RetrofitDelta-device-check.json`. Open the saved file to check that it can be read.
4. The report contains the app ID and version, Android API level, UTC time, installed APK hash when readable, and check results. It excludes your field entries and device identifiers. Review it before sharing. The app does not send it anywhere.
5. Complete the manual visit steps below. When reporting a failure, give the phone model, Android version and the step that failed. Use the diagnostic report, never a real visit or payroll record.

![Simulated Android 15 device check dialog showing six successful local checks and the Save report button](docs/images/check-dialog.png)

*Example from Robolectric on simulated Android 15. Six passing checks cover JSON, dates, field types, length limits, preferences and private file access. They do not verify actual hardware, the external picker or the full inspection workflow. The physical_device_confirmed flag stays false because the app cannot attest to device type.*

### Install and record a visit

Transfer `Android\RetrofitDelta-Field.apk` privately to an authorized Android test device. Open the file with the device’s package installer. If your device policy blocks the build, use an approved test device. Export important visits before replacing or uninstalling an existing version.

1. Open **RetrofitDelta Field Pilot**. The app works offline. It keeps one draft and a separate list of saved visits.
2. Enter the synthetic example below. Use the same building name as the imported desktop record.
3. Tap **Save visit on device** twice. Open **Saved visits** to confirm there is only one copy. Reopen the app and check the draft.
4. Tap **Export current note as JSON**, or select a saved visit and choose **Export**. Pick a private location in the Android file picker. Check that the file exists before clearing a draft.

| Field | Device check example |
| --- | --- |
| Building name | Harbor Point |
| Inspector | QA |
| Visit date | Keep today’s date |
| Equipment | HVAC |
| Finding | Observed |
| Inspection notes | Checked fan B2 |

![RetrofitDelta Field visit form with the QA note and save and export controls](docs/images/field.png)

*The Android form is rendered from the app’s Kotlin activity using Robolectric on simulated Android 15. System styling and the file picker may differ on your device.*

### Bring a visit into the report

Transfer the JSON file privately to the PC. In **My buildings**, open **Harbor Point** in Seattle and select **Record inspection**. Choose the JSON file, confirm the building, date, equipment and notes, then choose **Save inspection**. Reopen the report to verify the note. There is no automatic synchronization.

![Desktop inspection form after importing the supplied sample JSON, showing Alex and the fan note](docs/images/inspection.png)

*No phone available? Use [inspection.json](Source/RetrofitDelta/examples/inspection.json) to try the desktop import. This sample uses Alex and a different note. The optional automated phone-file check requires the QA example above.*

**Since version 1.1.1**, the app keeps unreadable visits on the device and opens the readable entries with a warning. Deleting a displayed entry targets that entry’s key. A unique suffix protects new visits that share a timestamp. The app does not reconstruct damaged records. Export readable records before troubleshooting.

## Payroll walkthrough

### Sign in without sharing keys

1. Launch **PayRunMirror**. In the native window choose **Account keys**. In browser mode, open `%USERPROFILE%\.payrunmirror\accounts.json` locally in a text editor after first launch.
2. Find `reviewer:analyst`. Copy only its generated value, without quotation marks. Paste it into the access key field and choose **Sign in**.
3. Select **Run 10,000-employee demo**. If the workspace already contains a run, choose **New run** and then **Run demo**.

> **Keep account keys private.** Never upload `accounts.json` or paste its contents into an issue, screenshot or chat. Anyone with access to this file can use the roles it contains.

### Check the demo result

Open **History** to check the inputs and policy. The first demo should show **10,000** employees in the approved roster, **90** employees flagged and **240** total findings. Multiple findings can refer to one employee. The generated run ID and time vary.

![PayRunMirror review history showing the synthetic roster, flagged count, findings and policy](docs/images/history.png)

Choose **Findings**, search for `E00001` and open the matching row. This example illustrates a missing payment. Compare the expected and actual values with the source records. Enter a reason in **Decision and evidence** before choosing an action.

| Action | When to use it |
| --- | --- |
| Correction needed | A discrepancy needs a source correction. Correct it in the originating system and verify a new export. |
| Accept variance | Evidence explains a legitimate difference. The original values stay in the report. |
| Reopen | A previous decision needs another review. |

**PayRunMirror never transfers money or changes provider records.** An accepted finding records a reviewer’s decision. It does not change an employee’s pay.

### Run your own file comparison

Choose **New run**. The included files are in [the payroll examples folder](Source/PayRunMirror/examples/). Select **March 2026**. Keep the example settings at **150%** overtime, **10%** salary change threshold and **0** minor units of tolerance. These are test inputs. Choose your own authorized policy for any later evaluation.

![New run screen with four file selectors, reporting period and three comparison settings](docs/images/new-run.png)

| Input | Demo with differences | Clean comparison |
| --- | --- | --- |
| Approved | [approved.csv](Source/PayRunMirror/examples/approved.csv) | `approved.csv` |
| Proposed | [proposed.csv](Source/PayRunMirror/examples/proposed.csv) | `parallel.csv` |
| Previous | [previous.csv](Source/PayRunMirror/examples/previous.csv) | Leave empty |
| Parallel | [parallel.csv](Source/PayRunMirror/examples/parallel.csv) | Leave empty |
| Expected result after **Verify files** | 240 findings | Zero findings |

The clean comparison deliberately uses the independently calculated file as the proposal. Leave both optional fields empty for that test. `expected.csv` is the demo answer key and should stay out of the upload form.

### Review, approve and export

- **Reviewer** checks the evidence for each variance. Refresh before making a decision if another reviewer may have edited the run.
- **Manager** signs in with the value for `manager:lead`. Try approving the clean comparison with an explanatory note. Approval requires every finding to be accepted and locks the report.
- **Employee** signs in with the value for `employee:E00001` to test a correction request on an open run. A new request creates a finding that blocks approval until reviewed.
- **CSV** exports all findings, including rows hidden by filters. **Full report** exports JSON with policy, input hashes, findings and history. Retain evidence before a manager deletes a run. Do not sum across rules to estimate exposure because one error may trigger several checks.

## Data formats

### Monthly electricity CSV

Use a UTF-8, comma-separated file with the exact header below. Keep the oldest month first, with one row for each consecutive calendar month. The web importer accepts up to 200,000 bytes and 360 months. Include at least 24 pre-upgrade months and one full post-upgrade month.

```csv
month,kwh,temp_c,occupancy_pct,hours,solar_kwh,rate_usd,kg_per_kwh
2023-01,154242.61,2.55,69.54,291.9,0.0,0.136,0.12
```

| Column | What to provide |
| --- | --- |
| `month` | Calendar month in `YYYY-MM` format |
| `kwh` | Gross site electricity including solar used on site |
| `temp_c` | Mean outdoor temperature in degrees Celsius |
| `occupancy_pct` | Comparable occupancy from 0 to 100 |
| `hours` | Operating hours, up to the number of hours in the month |
| `solar_kwh` | Total on-site generation, zero if absent |
| `rate_usd` | Marginal electricity price in USD per kWh |
| `kg_per_kwh` | Grid emissions factor in kg CO₂e per kWh |

Without storage, gross use equals grid imports plus generation minus exports. A drop in grid imports caused by solar can look like an efficiency improvement if you use the wrong meter boundary. Check the meter identity and floor area across the full period. Resolve missing readings instead of entering zeros. Record the source of each emissions factor.

### Payroll CSV

Use UTF-8, a single header row, up to 50,000 data rows and 12 MB per file. Preserve leading zeros and the case of employee IDs. IDs must begin with a letter or digit and contain at most 48 ASCII letters, digits, periods, underscores or hyphens. Leave personal names, bank details and tax identifiers out of the files.

**Approved roster**

```csv
employee,period,source,currency,fx,base,bonus,deduction,minutes,hourly,leave
```

**Proposed, previous and parallel exports**

```csv
employee,period,currency,base,bonus,ot,deduction,net,leave
```

Use the current period for approved, proposed and parallel files. Previous uses the preceding calendar month. `source` is the contract currency, `currency` is the payment currency and `fx` is payment units per source unit. Use `1` for the same currency. Enter approved overtime and leave balances in whole minutes. `ot` is overtime pay in the proposed file.

The engine rounds individual converted components half up to the currency precision. Differences are actual minus expected. A tolerance of 1 means one smallest currency unit, such as USD 0.01. Parallel comparisons check exact values. Consult the [payroll import contract](Source/PayRunMirror/README.md#import-contract) for currency precision, allowed amounts and rule details.

## Backups

Close each app and its browser control dialog before copying data. Store backups in a private, access-controlled location. Keep the current copy until you have tested a restore using a disposable profile.

| Application | What to back up |
| --- | --- |
| RetrofitDelta for Windows | The entire `%LOCALAPPDATA%\RetrofitDelta\Data` folder, including `workspace.sqlite` |
| PayRunMirror for Windows | The entire `%USERPROFILE%\.payrunmirror` folder, including `runs.db` and the private `accounts.json` |
| RetrofitDelta Field | Export each saved visit as JSON and verify it on the PC before uninstalling. The phone app has no bulk restore feature. |

To restore a desktop copy, stop the application, preserve the existing folder separately, copy your verified backup back to the same location and reopen the same app version. Check a known building revision or test run before continuing. The Windows uninstallers leave user records and keys in place. Exports and separate backups also remain.

**Privacy boundaries.** These are local evaluation builds. The energy app has no user login. PayRunMirror’s role keys share a Windows profile. Application storage has no built-in encryption. Keep local services on loopback and protect devices, account files, notes and downloads. Use synthetic data until the relevant engineering, security and payroll owners approve a real deployment.

## Testing

### Changes in 1.1.3

| Where | What changed | How to check |
| --- | --- | --- |
| Field Pilot | Long names and findings can be corrected before saving. The app previously kept only the first part. | Paste a 101-letter building name. Saving and exporting should stop. Shorten the name to 100 letters and try again. |
| Saved visits | Duplicate checks compare the contents of a visit across different JSON formatting. Damaged trailing data and broken Unicode are rejected. | Save the same visit twice, then change just the finding and save again. Expect two separate entries. |
| RetrofitDelta | The importer rejects malformed UTF-8 and invalid text in inspection files. The API rejects a Boolean floor area. | Import a valid note. Select a damaged file. The first draft should remain intact. |
| PayRunMirror | The API requires integer review positions and versions. New timestamps retain microseconds. | The regression suite checks that sending false as a position leaves the first finding untouched. It also checks two runs created within a single second. |

Names are limited to 100 UTF-16 units and notes to 2,000 after trimming. Some characters, including many emoji, use two units. The phone rejects edits longer than 16,384 units in one field to bound draft size. Recheck older visits against your original notes. Text cut off by an earlier build cannot be restored automatically.

### Earlier Windows fixes in 1.1.1

| Issue | How to check the fix |
| --- | --- |
| An empty optional payroll file could be ignored | Select a zero-byte previous or parallel file. The form identifies it and stops the comparison. Leaving an optional slot unused still works. |
| Damaged or duplicate account settings caused inconsistent sign-in behavior | PayRunMirror checks the whole account file and reports a configuration problem before allowing access. Use unique IDs and distinct printable ASCII keys of at least 32 characters without leading or trailing spaces. Keep a backup before editing settings. |
| An invalid inspection upload could erase work in progress | Enter a manual draft, then try an invalid JSON file. The draft stays visible. A valid import replaces it. |
| Unintended dates and ambiguous readings could be accepted | The energy API now requires real calendar dates in YYYY-MM-DD form, rejects numeric timestamps and checks the UTF-8 file size before trimming. Use ASCII digits without underscores for meter readings. |
| The energy preview could get out of sync with edited inputs | Import inputs are disabled while the app reads a file or awaits the preview. Recheck the readings after a change. |

### What changed in Field Pilot 1.1.2

- The app handles damaged draft fields individually so a wrong stored type does not block startup.
- It rejects non-text JSON values and invalid calendar dates when decoding saved visits.
- It ignores repeated file-picker responses if no export remains pending. Document writes run in the background. A provider that rejects the initial write mode can use the alternate mode for the newly created file.
- The [on-device checks](Source/RetrofitDelta/android/app/src/main/java/org/retrofitdelta/field/DeviceCheck.kt) use synthetic data. The [Android test suite](Source/RetrofitDelta/android/app/src/test/java/org/retrofitdelta/field/VisitTest.kt) includes picker cancellation, activity recreation, write failures, export retries, saved visits, draft recovery and diagnostic report privacy.

The Windows package version covers the application scripts, compiled web assets and setup files. Individual Rust crate versions can differ from the installer version.


The [test report](Verification/TEST-REPORT.md) describes the packaged builds. The following results apply to the software supplied with this guide. The [simulation log](Verification/simulation.txt) also covers 480 controlled energy experiments. Of these, 464 were fitted and 16 were rejected because the baseline could not distinguish the required effects. This is a synthetic benchmark, so it does not establish accuracy on real buildings.

| Check | Recorded result |
| --- | --- |
| Python and Rust | 37 Python tests and 4 Rust tests passed across both projects |
| Desktop web interfaces | Local Chromium workflows passed using isolated test data |
| Android activity | 18 tests per simulated API level (26, 30, 33, 34 and 35). All 90 executions passed. |
| APK | Signature schemes v2 and v3 and file alignment verified |
| Windows installer contents | 3,588 extracted files matched staged files. Static checks covered 205 x64 binaries. |
| Native Windows installation, desktop windows and physical Android behavior | Still require device testing |

The desktop services ran on Linux with Linux-native dependencies. The Windows executable files have not been run on Windows here. The Android tests use Robolectric. The available checks do not establish production readiness.

### Collect results on test devices

1. Follow [DEVICE-TESTS.txt](DEVICE-TESTS.txt) on a test profile. Install both Windows apps and close them after the manual checks.
2. Optionally copy the **QA** inspection exported by the phone into the extracted ZIP’s top folder as `phone-test.json`. Do not use a real inspection or the Alex sample for this check.
3. Double-click `Verification\Check-Windows.cmd`. Open the generated `Device-results-*.txt` beside this README. The script checks installed files, shortcuts, uninstall entries and local services with temporary data.
4. Developers with an already authorized Android test device and SDK Platform Tools can run `Verification\Check-Android.cmd`. Provide the full path to the trusted `adb.exe`. Review `Phone-results-*.txt`. The check compares the installed APK hash, launches the app and checks which activity is in front.
5. Record any **FAIL** or **SKIPPED** result and what you saw. A skipped step remains unverified. Review reports before sharing. Include the app version, OS version, exact step and error text, with credentials and real data removed.

## Troubleshooting

| What happened | What to try |
| --- | --- |
| Readme images are missing | Extract the entire ZIP. Keep `docs/images` next to the guide in its original folder structure. Open `README.html` locally. |
| Windows cannot verify the publisher | The installers are unsigned. Confirm the source and hashes. Follow your device policy and do not disable security controls. |
| Desktop opens blank or printing fails | Close the app, then use its **in browser** shortcut. If needed, have your administrator check WebView2. |
| Startup fails | Confirm extraction and installation completed. Check `%LOCALAPPDATA%\RetrofitDelta\startup.log` or `%LOCALAPPDATA%\PayRunMirror\startup.log` locally. |
| A saved building disappeared | Select **My buildings**. Check the Windows profile and whether you launched the installed or source edition. Their energy databases are separate. |
| Energy import is rejected | Compare the header with `harbor.csv`. Check missing months, units, the upgrade month and baseline length. A climate condition missing from the baseline may require more history. |
| The field note belongs to another building | Check the name and city in the desktop report. Return to the phone and export the correct visit. A name alone cannot distinguish two sites with identical names. |
| PayRunMirror rejects the key | Open the account file for the current user. Copy only the requested role’s value. Check for quotation marks or extra spaces. |
| Payroll totals differ from the demo | Check the four file positions, March 2026 period, February previous file, policy settings and search filters. Use all four files for the 240-finding comparison. |
| Two Field icons appear | Open **RetrofitDelta Field Pilot** for this build. The original Field app keeps its own visits. Export them before considering removal. |

## Source code

### Where to find everything

| Folder or file | Contents |
| --- | --- |
| `Windows` and `Android` | Two Windows x64 installers and the RetrofitDelta Field APK |
| [RetrofitDelta](Source/RetrofitDelta/README.md) | Python API and model, Rust feature calculations, TypeScript and React UI, Kotlin app, Tauri desktop shell, examples and tests |
| [PayRunMirror](Source/PayRunMirror/README.md) | Python API and import validation, Rust payroll engine, TypeScript and React UI, Tauri shell, examples and tests |
| [Packaging](Source/packaging/BUILD.md) | Windows staging scripts, runtime setup, NSIS installer and Android build notes |
| [Verification](Verification/TEST-REPORT.md) | Test results, payload hashes and device-check scripts |
| `Notices` | Included dependency and runtime notices. Review component licenses before redistributing. |
| `docs/images` | Nine interface images and four diagrams, plus editable SVG copies of the diagrams |

### Run from source on Windows

These commands are for developers. The packaged installers already include the runtimes. Start each command block from the extracted ZIP root, in a separate PowerShell window. Source setup downloads dependencies on first use.

**RetrofitDelta** needs Python 3.12 with pip and the Windows launcher. The supplied web bundle runs without Node.js. A NumPy implementation is available when the Rust feature engine is absent.

```powershell
Set-Location .\Source\RetrofitDelta
.\start.bat
```

The source server uses `http://127.0.0.1:8765/`. See [development instructions](Source/RetrofitDelta/docs/DEVELOPMENT.md) for building the Rust engine, React interface, Kotlin app and optional PostgreSQL configuration.

**PayRunMirror** source setup needs Python 3.12, stable Rust with Cargo and a suitable linker. The usual Windows MSVC setup requires C++ build tools and the Windows SDK. Use a disposable Windows profile or a separate test directory to keep developer accounts apart from installed data.

```powershell
Set-Location .\Source\PayRunMirror
$env:PM_HOME = Join-Path $env:LOCALAPPDATA 'PayRunMirror-Source-Test'
.\Start-Windows.cmd
```

Open `http://127.0.0.1:8787/`. The account file for this example is under `%LOCALAPPDATA%\PayRunMirror-Source-Test`. End either development server with **Ctrl+C** in its terminal.

### How the components fit together

Both Windows shells start a loopback service, wait for it to report a port and open the local interface. Each installed app uses SQLite. PostgreSQL settings are for separate source deployments. Changing a database setting does not move existing data.

- **Energy** validates the monthly CSV, constructs weather and operating features, fits the baseline with SciPy, stores building revisions and uses DuckDB to summarize monthly results. The Android app exchanges one JSON note at a time.
- **Payroll** normalizes approved and proposed CSV files, sends the comparison to the Rust engine and stores findings, source hashes and review history. DuckDB can summarize an exported CSV using `analytics.py`.

For build prerequisites and regression tests, see the [energy test record](Source/RetrofitDelta/docs/TESTING.md), [payroll test record](Source/PayRunMirror/TESTING.md) and [packaging guide](Source/packaging/BUILD.md). Private signing keys, user databases and external SDKs are excluded.

[Back to installation](#installation) · [Quick-start text](START-HERE.txt) · [Device checklist](DEVICE-TESTS.txt)

