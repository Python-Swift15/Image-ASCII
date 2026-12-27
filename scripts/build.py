"""Build and smoke-test on the target operating system. Run from the repo root."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PY3imageascii import APP_VERSION


def run(*command):
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def verify(executable, report):
    completed = subprocess.run([str(executable), "--smoke-test", str(report)], cwd=ROOT)
    if not report.exists():
        raise RuntimeError(f"The packaged app did not create its smoke-test report (exit {completed.returncode}).")
    data = json.loads(report.read_text(encoding="utf-8"))
    print(json.dumps(data, indent=2), flush=True)
    if completed.returncode or not data.get("passed"):
        raise RuntimeError(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True, help="Platform and CPU label used in the download name")
    args = parser.parse_args()
    os.chdir(ROOT)
    output = ROOT / "release-assets"
    output.mkdir(exist_ok=True)
    reports = ROOT / "validation"
    reports.mkdir(exist_ok=True)
    options = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--noupx",
               "--name", "ImageASCIIStudio", "--hidden-import", "PIL._tkinter_finder"]
    if sys.platform == "darwin":
        options += ["--windowed", "--onedir", "--osx-bundle-identifier", "org.python-swift15.imageascii"]
    else:
        options += ["--onefile"]
        if sys.platform == "win32":
            options += ["--windowed"]
    run(*options, "PY3imageascii.py")
    name = f"Image-ASCII-v{APP_VERSION}-{args.label}"
    if sys.platform == "darwin":
        bundle = ROOT / "dist" / "ImageASCIIStudio.app"
        verify(bundle / "Contents" / "MacOS" / "ImageASCIIStudio", reports / f"{args.label}.json")
        stage = ROOT / "build" / "dmg-stage"
        stage.mkdir(exist_ok=True)
        shutil.copytree(bundle, stage / bundle.name, symlinks=True, dirs_exist_ok=True)
        (stage / "Applications").symlink_to("/Applications", target_is_directory=True)
        shutil.copy2(ROOT / "README.md", stage / "README.md")
        package = output / (name + ".dmg")
        run("hdiutil", "create", "-volname", "Image ASCII Studio", "-srcfolder", stage,
            "-ov", "-format", "UDZO", package)
        run("hdiutil", "verify", package)
    elif sys.platform == "win32":
        executable = ROOT / "dist" / "ImageASCIIStudio.exe"
        verify(executable, reports / f"{args.label}.json")
        package = output / (name + ".exe")
        shutil.copy2(executable, package)
    else:
        executable = ROOT / "dist" / "ImageASCIIStudio"
        verify(executable, reports / f"{args.label}.json")
        stage = ROOT / "build" / "linux-stage" / "ImageASCIIStudio"
        stage.mkdir(parents=True, exist_ok=True)
        shutil.copy2(executable, stage / executable.name)
        (stage / executable.name).chmod(0o755)
        shutil.copy2(ROOT / "README.md", stage / "README.md")
        (stage / "ImageASCIIStudio.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=Image ASCII Studio\n"
            "Exec=ImageASCIIStudio\nTerminal=false\nCategories=Graphics;\n", encoding="utf-8")
        package = output / (name + ".tar.gz")
        with tarfile.open(package, "w:gz") as archive:
            archive.add(stage, arcname="ImageASCIIStudio")
    manifest = {"version": APP_VERSION, "platform": sys.platform, "architecture": platform.machine(),
                "file": package.name, "sha256": hashlib.sha256(package.read_bytes()).hexdigest(),
                "gui_smoke_test": "passed", "python": platform.python_version()}
    (reports / f"{args.label}-build.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
