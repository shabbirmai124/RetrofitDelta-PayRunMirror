"""Compare a 7-Zip extraction to the input tree and audit binary imports."""

import hashlib
import sys
from pathlib import Path
import pefile

name = sys.argv[1]
src = Path("stage") / name
extracted = Path("confirm") / name
assert src.is_dir() and extracted.is_dir()
assert {
    p.relative_to(extracted)
    for p in extracted.rglob("*")
    if p.is_file() and "$PLUGINSDIR" not in p.parts
} == {p.relative_to(src) for p in src.rglob("*") if p.is_file()}
total = 0


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


for path in src.rglob("*"):
    if not path.is_file():
        continue
    dest = extracted / path.relative_to(src)
    assert dest.is_file(), str(path)
    assert sha(path) == sha(dest), str(path)
    total += 1
print(name, total, "staged files matched after installer extraction")
dlls = {p.name.lower() for p in extracted.rglob("*") if p.suffix.lower() == ".dll"}
system = set(
    "advapi32 bcrypt bcryptprimitives cabinet combase comctl32 crypt32 dwmapi gdi32 imm32 iphlpapi kernel32 msi msimg32 msvcrt ntdll ole32 oleaut32 propsys rpcrt4 rstrtmgr shell32 shlwapi user32 userenv version winmm ws2_32".split()
)
binaries = 0
for p in extracted.rglob("*"):
    if p.suffix.lower() not in (".exe", ".dll", ".pyd") or "$PLUGINSDIR" in p.parts:
        continue
    image = pefile.PE(str(p), fast_load=True)
    assert image.FILE_HEADER.Machine == 0x8664, p
    if p.name == name + ".exe":
        assert image.OPTIONAL_HEADER.Subsystem == 2
    image.parse_data_directories(directories=[1, 13])
    for dep in getattr(image, "DIRECTORY_ENTRY_IMPORT", []) + getattr(
        image, "DIRECTORY_ENTRY_DELAY_IMPORT", []
    ):
        module = dep.dll.decode().lower()
        assert (
            module.startswith(("ext-ms-", "api-ms-"))
            or module in dlls
            or module.removesuffix(".dll") in system
        ), (p, module)
    image.close()
    binaries += 1
print(binaries, "x64 PE files checked for declared DLL names")
print("Embedded runtime paths and bundled service")
assert (extracted / "runtime/python312._pth").read_text().splitlines() == [
    "python312.zip",
    ".",
    "..\\app",
    "packages",
]
for f in (
    "runtime/python.exe",
    "app/service.py",
    "runtime/packages/fastapi/__init__.py",
    "WebView2Loader.dll",
    "runtime/python312.zip",
    name + ".exe",
):
    assert (extracted / f).is_file(), f
assert not any(
    p.name in ("accounts.json", "runs.db", "workspace.sqlite")
    for p in extracted.rglob("*")
)
print("PASS")
exports = {}
for p in extracted.rglob("*"):
    if p.suffix.lower() != ".dll" or "$PLUGINSDIR" in p.parts:
        continue
    with pefile.PE(str(p), fast_load=True, max_symbol_exports=65536) as file:
        file.parse_data_directories(directories=[0])
        symbols = getattr(getattr(file, "DIRECTORY_ENTRY_EXPORT", None), "symbols", [])
        entries = {s.name or s.ordinal for s in symbols} | {s.ordinal for s in symbols}
        if p.name.lower() in exports:
            assert entries == exports[p.name.lower()]
        exports[p.name.lower()] = entries
count = 0
errors = []
for p in extracted.rglob("*"):
    if p.suffix.lower() not in (".exe", ".dll", ".pyd") or "$PLUGINSDIR" in p.parts:
        continue
    with pefile.PE(str(p), fast_load=True, max_symbol_exports=65536) as img:
        img.parse_data_directories(directories=[1, 13])
        for dep in getattr(img, "DIRECTORY_ENTRY_IMPORT", []) + getattr(
            img, "DIRECTORY_ENTRY_DELAY_IMPORT", []
        ):
            mod = dep.dll.decode().lower()
            if mod not in exports:
                continue
            for item in dep.imports:
                sym = item.name or item.ordinal
                if sym not in exports[mod]:
                    errors.append((p.name, mod, sym))
                count += 1
print(count, "imports of bundled DLL symbols;", len(errors), "missing", errors[:5])
assert not errors
