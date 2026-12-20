"""Reproducible Windows folder build, dependency notices, smoke test and archive."""
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def licenses(target):
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(sys.base_prefix) / "LICENSE.txt", target / "Python.txt")
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        pkg = line.split("==")[0]
        dist = metadata.distribution(pkg)
        for item in dist.files or []:
            if not item.name.lower().startswith(("license", "licence", "notice", "copying")):
                continue
            if ".." in item.parts or item.is_absolute():
                continue
            dest = target / pkg / Path(item)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dist.locate_file(item), dest)


def check_app(exe, work):
    with TemporaryDirectory(dir=work) as tmp:
        report = Path(tmp) / "smoke.json"
        subprocess.run([str(exe), "--self-test", str(report)],
                       cwd=tmp, timeout=120, check=True)
        result = json.loads(report.read_text(encoding="utf-8"))
        if (result.get("pages") != 5 or result.get("watchdog") != "ready"
                or result.get("no_hand_frames") != 60 or "error" in result):
            raise RuntimeError(f"Failed smoke check for {exe.name}")
        print(exe.name, result)


def build():
    os.chdir(ROOT)
    if sys.platform != "win32" or sys.prefix == sys.base_prefix:
        raise SystemExit("Run build.cmd from a Windows checkout after install.cmd.")
    scratch = Path(os.environ.get("AIRPOINTER_BUILD_ROOT", ROOT)).resolve()
    dist, work = scratch / "dist", scratch / "build"
    work.mkdir(parents=True, exist_ok=True)
    os.environ["MPLBACKEND"] = "Agg"
    os.environ["MPLCONFIGDIR"] = str(work / "mpl-cache")
    os.environ["PYINSTALLER_CONFIG_DIR"] = str(scratch / "pack-cache")
    for args in (["pip", "check"], ["unittest", "discover", "-s", "tests"]):
        subprocess.run([sys.executable, "-m", *args], check=True)
    package = dist / "AirPointer"
    standalone = dist / "AirPointer-Windows-x64.exe"
    with TemporaryDirectory(dir=work) as tmp:
        notices = Path(tmp)
        licenses(notices / "licenses")
        for doc in ("LICENSE", "THIRD_PARTY.md", "requirements.txt",
                    "docs/LGPL-3.0-only.txt", "docs/GPL-3.0-only.txt"):
            (notices / doc).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / doc, notices / doc)
        env = dict(os.environ, AIRPOINTER_NOTICES=tmp)
        subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm",
                        "--workpath", str(work), "--distpath", str(dist), "AirPointer.spec"],
                       env=env, check=True)
        shutil.copytree(notices, package, dirs_exist_ok=True)
    for doc in ("README.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md",
                "docs/TROUBLESHOOTING.md", "docs/VERIFICATION.md"):
        dest = package / doc
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / doc, dest)
    check_app(package / "AirPointer.exe", work)
    check_app(standalone, work)
    archive = dist / "AirPointer-Windows-x64.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        for path in sorted(package.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(dist))
    with (dist / "SHA256SUMS.txt").open("w", encoding="ascii", newline="\n") as checksums:
        for file in (standalone, archive):
            with file.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            print(f"{digest}  {file.name}", file=checksums)
            print(file, digest)


if __name__ == "__main__":
    build()
