# Windows packaging

The installed edition consists of an x64 Tauri shell, a private CPython environment, local app code, HTML assets and compiled Rust engines. The shell starts its own service with a hidden console, uses the dynamically assigned loopback port reported by that process and closes the service through a pipe. The browser shortcut uses the same service. It bypasses native WebView initialization.

These are build instructions for maintainers. End users only need the installer.

## Windows x64 build inputs

Work from the Source directory. The distributed executables were built on Linux using MinGW-w64, a Rust Windows GNU target, the locked Cargo dependencies, NSIS 3.11, and public Windows x64 Python wheels. For a rebuild install the toolchains for your host. Provide the MinGW cross compiler and windres on PATH. Use Rust with the x86_64-pc-windows-gnu target and Python 3.12. Install pefile for the payload checks.

Obtain the official CPython 3.12.10 Windows x64 embeddable ZIP and extract it into build/python. Install the Windows packages into separate staging directories. The files base.txt and extra.txt enumerate the versions used.

```sh
python -m pip install --no-compile --target build/packages/Base --platform win_amd64 --python-version 3.12 --only-binary=:all: -r packaging/base.txt
python -m pip install --no-compile --target build/packages/Extra --platform win_amd64 --python-version 3.12 --only-binary=:all: -r packaging/extra.txt
export CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=x86_64-w64-mingw32-gcc
cargo build --release --locked --target x86_64-pc-windows-gnu --manifest-path PayRunMirror/Cargo.toml
cargo build --release --locked --target x86_64-pc-windows-gnu --manifest-path RetrofitDelta/engine/Cargo.toml
export CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_DEV_INCREMENTAL=false
cargo build --locked --target x86_64-pc-windows-gnu --manifest-path PayRunMirror/desktop/Cargo.toml
cargo build --locked --target x86_64-pc-windows-gnu --manifest-path RetrofitDelta/desktop/Cargo.toml
```

The shell sources are in each desktop/src directory. The packaging/desktop.rs file is a shared template. Its two product placeholders are replaced with the product name and a boolean identifying the payroll project. Both checked-in product files are ready to compile. The desktop builds use the Cargo development profile with debug symbols removed. The mathematical engines use the release profile.

Use the x64 WebView2Loader.dll from the locked webview2-com-sys 0.39.1 crate. The following commands assume it is copied to build/WebView2Loader.dll. For the distributed build the shell binaries were stripped with x86_64-w64-mingw32-strip --strip-all before packaging. Keep the checked-in web bundles or rebuild them following the project READMEs.

```sh
python packaging/stage.py PayRunMirror --out stage --python build/python --packages build/packages --loader build/WebView2Loader.dll --desktop PayRunMirror/desktop/target/x86_64-pc-windows-gnu/debug/payrunmirror.exe --engine PayRunMirror/target/x86_64-pc-windows-gnu/release/payrun-engine.exe
python packaging/stage.py RetrofitDelta --out stage --python build/python --packages build/packages --loader build/WebView2Loader.dll --desktop RetrofitDelta/desktop/target/x86_64-pc-windows-gnu/debug/retrofitdelta-desktop.exe --engine RetrofitDelta/engine/target/x86_64-pc-windows-gnu/release/retrofit-engine.exe
python packaging/make_installer.py stage/PayRunMirror Windows
python packaging/make_installer.py stage/RetrofitDelta Windows
```

Use a fresh stage directory. The installer uses the standard 32-bit Unicode NSIS bootstrap to deliver x64 applications on x64 Windows. User records belong outside the program directory. Extract each installer through 7-Zip to confirm/PayRunMirror and confirm/RetrofitDelta, then run packaging/check_payload.py with the product name. On Windows run packaging/verify_service.py against the installed folder with --native. Linux verification uses Linux dependencies and a host build of the engine at the default source location.

## Android

The Android Studio project in RetrofitDelta/android defines the field application. Use the Gradle settings in the project and your own release signing configuration for a public distribution. The shipped test APK was assembled directly with the Kotlin 2.1.20 compiler, D8 8.7.18, AAPT2, zipalign and apksigner. It targets API 35, with API 26 minimum. For this direct packaging route the resources were linked against the Android 13 framework resource archive, while the Gradle project selects compile SDK 35. No SDK-specific permission is required. Field Pilot 1.1.3 retains the Pilot 1.1.2 local test certificate. Set the application ID to org.retrofitdelta.field.pilot and retain org.retrofitdelta.field.MainActivity as the fully qualified activity name. Use version code 5. The pilot installs beside Field 1.1.1. An independent build signed with a different key needs a different application ID to coexist with this pilot. The private key and password are excluded.

Run the field tests using :app:testDebugUnitTest. The JVM serialization checks in RetrofitDelta/tests/FieldTest.kt use the org.json library. The Android UI tests use Robolectric 4.14.1, JUnit 4.13.2 and APIs 26, 30, 33, 34 and 35. They cover draft restoration, deduplication, the system file picker request, a simulated output stream and deletion.
