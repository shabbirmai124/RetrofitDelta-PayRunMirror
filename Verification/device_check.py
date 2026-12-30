"""Local evaluation only. Never print subprocess output or user paths to the report."""
from pathlib import Path
from datetime import datetime,timezone
import json
import hashlib
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAMES = ("PayRunMirror", "RetrofitDelta")
def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def matches(base, files):
    return bool(files) and all((base/key).is_file() and sha(base/key)==value
                               for key,value in files.items())

def registration(name):
    import winreg
    key = r"Software\Microsoft\Windows\CurrentVersion\Uninstall" + "\\" + name
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as handle:
        return winreg.QueryValueEx(handle,"DisplayVersion")[0]=="1.1.3"

def services(root, phone=None):
    cmd = [root/"runtime/python.exe","-B", HERE/"verify_service.py",root,"--native"]
    if phone:
        cmd += ["--field-export", phone]
    result = subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                            timeout=420,stdin=subprocess.DEVNULL)
    return result.returncode==0

def run():
    if sys.platform!="win32":
        print("Run this check on Windows.")
        return 2
    results = []
    manifest = json.loads((HERE/"payload.json").read_text(encoding="utf-8"))
    def record(label,status):
        results.append(label+" = "+status)
        print(results[-1],flush=True)
    def check(label,fn):
        try:
            ok=fn()
            record(label,"PASS" if ok else "FAIL")
            return ok
        except Exception as e:
            record(label,"FAIL ("+type(e).__name__+")")
            return False
    record("UTC", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    record("Windows build",str(sys.getwindowsversion().build))
    for f,h in manifest["binaries"].items():
        check(f,lambda:sha(ROOT/f)==h)
    phone=ROOT/"phone-test.json"
    for name in NAMES:
        root=Path(os.environ["LOCALAPPDATA"])/"Programs"/name
        menu=Path(os.environ["APPDATA"])/"Microsoft"/"Windows"/"Start Menu"/"Programs"/name
        check(name+" uninstall entry",lambda:registration(name) and (root/"Uninstall.exe").is_file())
        check(name+" Start menu",lambda:all((menu/(name+s+".lnk")).is_file() for s in (""," in browser")))
        if not check(name+" installed files",lambda:matches(root,manifest[name])):
            record(name+" service","SKIPPED")
            continue
        check(name+" isolated service",lambda:services(root))
        if name=="RetrofitDelta" and phone.is_file():
            check("Supplied synthetic JSON import and readback",lambda:services(root,phone))
    if not phone.is_file(): record("Supplied synthetic JSON import and readback","SKIPPED")
    record("Windows installer UI, app windows and Android device","MANUAL CHECKS REQUIRED")
    out=ROOT/("Device-results-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".txt")
    with out.open("x",encoding="utf-8") as f:
        f.write("\n".join(results)+"\n")
    print("Saved",out.name)
    return int(any(" = FAIL" in line for line in results))

if __name__=="__main__":
    sys.exit(run())
