"""Discover and stage manually approved builds. Never execute a download."""

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from importlib import import_module
from pathlib import Path

REPOSITORY = "Smartappli/AIMER_2027"
authenticode = import_module(
    f"{__package__}.hospital_authenticode" if __package__ else "hospital_authenticode"
)
WORKFLOW = "installer-packages.yml"
RUNNERS = {
    ("win32", "amd64"): "windows-2025",
    ("linux", "x86_64"): "ubuntu-24.04",
    ("linux", "aarch64"): "ubuntu-24.04-arm",
    ("darwin", "arm64"): "macos-26",
}
SHA = re.compile("[0-9a-f]{40}")


def arguments(commands):
    updates = commands.add_parser("update", help="Check or stage a verified hospital package")
    actions = updates.add_subparsers(dest="operation", required=True)
    actions.add_parser("check", help="Print the latest approved build for this platform")
    fetch = actions.add_parser("fetch", help="Download and verify the specified build")
    fetch.add_argument("commit", help="Full approved commit SHA")
    fetch.add_argument("destination", type=Path, help="New directory for the verified archive")
    apply = actions.add_parser("apply", help="Upgrade a stopped installation in a separate project")
    apply.add_argument("commit", help="Full approved commit SHA")
    apply.add_argument("archive", type=Path, help="Previously staged native installer")
    apply.add_argument("destination", type=Path, help="New private directory for the upgrade")
    apply.add_argument(
        "--maintenance",
        required=True,
        action="store_true",
        help="Confirm that jobs have drained and access is blocked until handover",
    )
    apply.add_argument(
        "--medical", action="store_true", help="Require a synthetic medical key check"
    )
    proof = actions.add_parser("verify", help="Verify an archive against an approved commit")
    proof.add_argument("commit")
    proof.add_argument("archive", type=Path)
    proof.add_argument("--bundle", type=Path, help="Offline attestation bundle")
    proof.add_argument("--trusted-root", type=Path, help="Independently provisioned trust root")


def gh(*args):
    env = dict(os.environ, GH_HOST="github.com", GH_PROMPT_DISABLED="1")
    try:
        proc = subprocess.run(
            ["gh", *args],
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=300,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(
            "GitHub CLI failed. Check gh, permissions, artifact availability and provenance"
        ) from exc
    return proc.stdout.decode("utf-8").strip()


def target():
    machine = platform.machine().lower()
    runner = RUNNERS.get((sys.platform, machine))
    if not runner:
        raise ValueError("No installer build is configured for this platform")
    suffix = "zip" if sys.platform == "win32" else "tar.gz"
    return runner, f"aimer-{sys.platform}-{machine}-*.{suffix}"


def latest():
    runner, _ = target()
    title = "Hospital packages " + ("macOS" if runner.startswith("macos") else "Windows and Linux")
    runs = json.loads(
        gh(
            "run",
            "list",
            "--repo",
            REPOSITORY,
            "--workflow",
            WORKFLOW,
            "--branch",
            "main",
            "--event",
            "workflow_dispatch",
            "--status",
            "success",
            "--limit",
            "30",
            "--json",
            "databaseId,headSha,displayTitle,conclusion,headBranch,event",
        )
    )
    for run in runs:
        if (
            run["displayTitle"] == title
            and run["event"] == "workflow_dispatch"
            and run["headBranch"] == "main"
            and run["conclusion"] == "success"
            and SHA.fullmatch(run["headSha"])
            and isinstance(run["databaseId"], int)
        ):
            return run["databaseId"], run["headSha"]
    raise ValueError("No approved build for this platform in the last 30 successful runs")


def verify(archive, commit, *, bundle=None, trusted_root=None):
    if not SHA.fullmatch(commit):
        raise ValueError("A full approved commit SHA is required")
    if archive.is_symlink() or not archive.is_file() or not archive.match(target()[1]):
        raise ValueError("Expected a regular installer archive for this platform")
    if bool(bundle) != bool(trusted_root):
        raise ValueError("Offline verification requires both a bundle and a trusted root")
    extra = []
    if bundle:
        extra = [
            "--bundle",
            str(bundle.resolve()),
            "--custom-trusted-root",
            str(trusted_root.resolve()),
        ]
    gh(
        "attestation",
        "verify",
        str(archive.resolve()),
        "--repo",
        REPOSITORY,
        "--signer-workflow",
        f"{REPOSITORY}/.github/workflows/{WORKFLOW}",
        "--source-digest",
        commit,
        "--source-ref",
        "refs/heads/main",
        "--deny-self-hosted-runners",
        *extra,
    )
    if archive.suffix.lower() == ".zip":
        return authenticode.verify_archive(archive)
    return None


def unpack(archive, commit, dest):
    # Copy first, verify those exact bytes in a private directory, then unpack.
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    local = dest / archive.name
    shutil.copyfile(archive, local)
    subject = verify(local, commit)
    if os.name == "nt":
        shutil.unpack_archive(local, dest, format="zip")
    else:
        shutil.unpack_archive(local, dest, format="gztar", filter="data")
    bundle = dest / "aimer"
    exe = bundle / ("aimer.exe" if os.name == "nt" else "aimer")
    version = json.loads((bundle / "version.json").read_text(encoding="utf-8"))
    if (
        version.get("commit") != commit
        or version.get("platform") != sys.platform
        or version.get("machine", "").lower() != platform.machine().lower()
        or not exe.is_file()
        or exe.is_symlink()
        or not exe.resolve().is_relative_to(dest)
    ):
        raise ValueError("The package does not match the approved commit or this host")
    if os.name == "nt" and (
        authenticode.publisher(exe) != subject
        or authenticode.publisher(Path(sys.executable)) != subject
    ):
        raise ValueError("Windows update publisher differs from the installed publisher")
    return exe


def candidate(exe, state, *action):
    env = dict(os.environ)
    # A frozen parent may otherwise lend its bundled libraries to the new installer.
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    if sys.platform == "linux":
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
        else:
            env.pop("LD_LIBRARY_PATH", None)
    subprocess.run([str(exe), "--directory", str(state), *action], check=True, env=env)


def handover(exe, state, destination, medical, installer):
    """Run only with the source stopped and its installer lock held throughout."""
    clone, repo = destination / "site", destination / "backup"
    installer.recovery.backup(state, repo, installer.vault)
    installer.recovery.restore(clone, repo, installer.vault)
    checks = ["check", "--medical"] if medical else ["check"]
    candidate(exe, clone, "validate")
    try:
        candidate(exe, clone, "up")
        candidate(exe, clone, *checks)
    except (OSError, subprocess.SubprocessError) as failure:
        try:
            candidate(exe, clone, "stop")
            config = json.loads((clone / "hospital.json").read_text(encoding="utf-8"))
            installer.recovery.source_volumes(config)  # refuses a project still in use
        except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
            raise ValueError(
                "Cannot confirm the candidate has stopped. Original left offline. Check both projects"
            ) from exc
        try:
            installer.run_operation(state, "up", medical, lambda stage: None)
        except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
            raise ValueError("Original restart needs attention. Keep traffic blocked") from exc
        raise ValueError(
            "Upgrade failed. The original installation restarted and passed checks"
        ) from failure
    print(
        f"Candidate passed checks. Use {exe} with --directory {clone}. Keep the original stopped."
    )


def operate(args, state, root, frozen, installer=None):
    if args.operation == "verify":
        verify(args.archive, args.commit, bundle=args.bundle, trusted_root=args.trusted_root)
        print(f"Verified package for {args.commit}")
        return
    run, commit = latest()
    current = None
    if frozen:
        current = json.loads((root / "version.json").read_text(encoding="utf-8")).get("commit")
    if args.operation == "check":
        print(json.dumps({"running_package": current, "approved_commit": commit, "run": run}))
        return
    if args.commit != commit:
        raise ValueError("The approved revision has changed. Check again before downloading")
    if frozen and (
        not current
        or not SHA.fullmatch(current)
        or gh("api", f"repos/{REPOSITORY}/compare/{current}...{commit}", "--jq", ".status")
        != "ahead"
    ):
        raise ValueError("The proposed revision must be a strict descendant of this package")
    dest = args.destination.expanduser().resolve()
    if dest.exists() or dest.is_relative_to(state) or dest.is_relative_to(root):
        raise ValueError("Use a new delivery directory outside the installation and software")
    if args.operation == "apply":
        if not frozen or installer is None:
            raise ValueError("Apply an update from the currently installed native package")
        if (state / installer.offline.MANIFEST).exists():
            raise ValueError("Offline sites require matching images for a new revision")
        with installer.exclusive_change(state):
            config = json.loads((state / "hospital.json").read_text(encoding="utf-8"))
            if args.medical and config["mode"] != "standalone":
                raise ValueError("Medical checks require a portal")
            installer.recovery.validate_state(state, dest, config, installer.vault)
            installer.recovery.check_mounts(state, config)
            installer.recovery.source_volumes(config)
            exe = unpack(args.archive.expanduser(), commit, dest)
            handover(exe, state, dest, args.medical, installer)
        return
    runner, pattern = target()
    dest.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tmpdir = Path(tmp)
        gh(
            "run",
            "download",
            str(run),
            "--repo",
            REPOSITORY,
            "--name",
            f"installer-{runner}",
            "--dir",
            str(tmpdir),
        )
        files = list(tmpdir.glob(pattern))
        if len(files) != 1:
            raise ValueError("Expected exactly one matching installer archive")
        verify(files[0], commit)
        dest.mkdir(mode=0o700)
        files[0].rename(dest / files[0].name)
    print(f"Verified {commit}. Archive staged in {dest}. Services unchanged.")
