"""Build and smoke-test a native hospital installer from an explicit Git tree."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Export public build inputs only. Never copy the operator's working directory.
INPUTS = (
    "LICENSE",
    "manage.py",
    "pyproject.toml",
    "uv.lock",
    "Dockerfile",
    ".dockerignore",
    "compose.knowledge.yaml",
    "compose.storage.yaml",
    "deploy/hospital",
    "deploy/postgres",
    "accounts",
    "AIMER2027",
    "website",
    "docs/avatars/assets",
    "locale",
    "imaging/.dockerignore",
    "imaging/Dockerfile",
    "imaging/pyproject.toml",
    "imaging/uv.lock",
    "imaging/workshop_ml",
    "imaging/evidence",
    "imaging/langchain_scientific_literature",
    "imaging/tools/check_debian_runtime.sh",
    "imaging/tools/build_ca.sh",
    "imaging/tools/refresh_literature.py",
    "imaging/secureagg",
    "tools/install_hospital.py",
    "tools/hospital_*.py",
    "tools/hospital_ui",
    "docs/hospital-installation.md",
    "docs/fr/hospital-installation.md",
    "docs/nl/hospital-installation.md",
    "docs/de/hospital-installation.md",
)


def freeze(app, work):
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onedir",
            "--name",
            "aimer",
            "--noupx",
            "--copy-metadata",
            "cryptography",
            "--copy-metadata",
            "cffi",
            "--copy-metadata",
            "pyinstaller",
            "--distpath",
            str(work / "dist"),
            "--workpath",
            str(work / "build"),
            "--specpath",
            str(work),
            "--paths",
            "tools",
            "--add-data",
            f"{app / 'tools' / 'hospital_ui'}:hospital_ui",
            *(
                arg
                for module in (
                    "hospital_wizard",
                    "hospital_build",
                    "hospital_authenticode",
                    "hospital_credentials",
                    "hospital_doctor",
                    "hospital_recovery",
                    "hospital_updates",
                    "hospital_handover",
                    "hospital_offline",
                    "hospital_maintenance",
                )
                for arg in ("--hidden-import", module)
            ),
            "tools/install_hospital.py",
        ],
        cwd=app,
        check=True,
    )
    bundle = work / "dist" / "aimer"
    app.rename(bundle / "app")
    for folder in (Path(sys.base_prefix), Path(os.__file__).parent):
        for name in ("LICENSE.txt", "LICENSE"):
            if (folder / name).is_file():
                shutil.copyfile(folder / name, bundle / "PYTHON-LICENSE.txt")
                return bundle
    raise ValueError("Python license missing from the build environment")


def smoke(bundle, scratch, *, compose=False):
    exe = bundle / ("aimer.exe" if os.name == "nt" else "aimer")
    assets = bundle / "_internal" / "hospital_ui"
    for filename in ("index.html", "messages.json", "ui.js", "ui.css"):
        if not (assets / filename).is_file():
            raise ValueError(f"Missing packaged wizard asset {filename}")
    state = scratch / "synthetic hospital"
    env = dict(os.environ, HOME=str(scratch), USERPROFILE=str(scratch))
    for name in ("AIMER_INSTALLER_KEY_FILE", "PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        env.pop(name, None)
    search_path = env["PATH"]
    env["PATH"] = ""
    base = [str(exe), "--directory", str(state)]
    subprocess.run(
        [
            *base,
            "standalone",
            "--site",
            "demo",
            "--domain",
            "example.org",
            "--name",
            "Example",
            "--admin-email",
            "admin@example.org",
            "--owner-email",
            "owner@example.org",
            "--configure-only",
        ],
        env=env,
        cwd=scratch,
        check=True,
        timeout=90,
    )
    if (
        not (state / "credentials.enc").is_file()
        or not (state / "ingress.nginx.conf.example").is_file()
    ):
        raise ValueError("Incomplete preparation from the packaged installer")
    if compose:
        env["PATH"] = search_path
        subprocess.run([*base, "validate"], env=env, cwd=scratch, check=True, timeout=90)


def build(output, *, compose=False, revision="HEAD"):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    tree = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", revision + "^{tree}"],
        cwd=ROOT,
        text=True,
    ).strip()
    commit = (
        subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", "--end-of-options", revision + "^{commit}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        ).stdout.strip()
        or None
    )
    name = f"aimer-{sys.platform}-{platform.machine().lower()}-{tree[:12]}"
    with tempfile.TemporaryDirectory(prefix="aimer-build-") as directory:
        work = Path(directory)
        source = work / "source.zip"
        subprocess.run(
            ["git", "archive", "--format=zip", "--output", str(source), tree, "--", *INPUTS],
            cwd=ROOT,
            check=True,
        )
        app = work / "app"
        with zipfile.ZipFile(source) as archive:
            archive.extractall(app)
        bundle = freeze(app, work)
        (bundle / "version.json").write_text(
            json.dumps(
                {
                    "commit": commit,
                    "tree": tree,
                    "platform": sys.platform,
                    "machine": platform.machine(),
                }
            )
            + "\n",
            encoding="utf-8",
        )
        fmt = "zip" if os.name == "nt" else "gztar"
        package = Path(
            shutil.make_archive(str(work / name), fmt, root_dir=bundle.parent, base_dir="aimer")
        )
        scratch = work / "extracted"
        if fmt == "gztar":
            shutil.unpack_archive(package, scratch, filter="data")
        else:
            shutil.unpack_archive(package, scratch)
        smoke(scratch / "aimer", scratch, compose=compose)
        publish(package, output)


def publish(package, output):
    with package.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    shutil.copyfile(package, output / package.name)
    (output / (package.name + ".sha256")).write_text(
        f"{checksum}  {package.name}\n", encoding="ascii"
    )
    print(f"Verified package {package.name} SHA-256 {checksum}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--compose", action="store_true", help="Also check the packaged Compose files"
    )
    parser.add_argument("--revision", default="HEAD", help="Commit or tree to export")
    options = parser.parse_args()
    build(options.output, compose=options.compose, revision=options.revision)
