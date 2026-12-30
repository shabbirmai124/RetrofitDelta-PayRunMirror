"""Optional ADB launch check for an already installed APK on a single test device."""
import hashlib
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys
import time

PACKAGE = "org.retrofitdelta.field.pilot"
ROOT = Path(__file__).resolve().parent.parent
APK = ROOT / "Android/RetrofitDelta-Field.apk"


def probe(call, expected, report):
    stage = "connected device"
    try:
        if call("get-state") != "device":
            raise ValueError
        stage = "Android version"
        sdk = int(call("shell", "getprop", "ro.build.version.sdk"))
        if sdk < 26:
            raise ValueError
        report.append("Android API level " + str(sdk))
        stage = "installed package path"
        value = call("shell", "pm", "path", PACKAGE)
        if not re.fullmatch(r"package:/[0-9A-Za-z./_+~=-]+/base\.apk", value):
            raise ValueError
        stage = "installed APK hash"
        digest = call("shell", "sha256sum", value[8:]).split()[0]
        if digest != expected:
            raise ValueError
        report.append("Installed APK matches archive SHA-256 = PASS")
        stage = "launch"
        output = call("shell", "am", "start", "-W", "-n", PACKAGE+"/org.retrofitdelta.field.MainActivity")
        if not re.search(r"(?m)^Status:\s*ok\s*$", output):
            raise ValueError
        time.sleep(3)
        stage = "foreground activity"
        activities = call("shell", "dumpsys", "activity", "activities")
        if not any("resumedactivity" in line.lower() and PACKAGE+"/" in line and
                   "MainActivity" in line for line in activities.splitlines()):
            raise ValueError
        report.append("App in foreground after launch = PASS")
        return 0
    except Exception as exc:
        report.append("Could not verify " + stage + " (" + type(exc).__name__ + ")")
        return 1


def main():
    report = ["ADB check " + datetime.now(timezone.utc).isoformat(timespec="seconds")]
    adb = Path(input("Full path of trusted adb.exe from your Android SDK: ").strip().strip('"'))
    if not adb.is_absolute() or adb.name.lower()!="adb.exe" or not adb.is_file():
        print("A local installation of Android Platform Tools is required for this optional check.")
        return 2

    def call(*args):
        return subprocess.run([str(adb), *args], timeout=40, check=True,
                              capture_output=True).stdout.decode("utf-8","replace").strip()

    result = probe(call, hashlib.sha256(APK.read_bytes()).hexdigest(), report)
    report.append("Device type and field workflows require manual confirmation.")
    text = "\n".join(report)+"\n"
    print(text)
    path = ROOT/("Phone-results-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".txt")
    with path.open("x",encoding="utf-8") as f:
        f.write(text)
    print("Saved",path.name)
    return result


if __name__=="__main__":
    sys.exit(main())
