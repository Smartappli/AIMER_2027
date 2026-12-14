"""Discover and stage manually approved builds. Never execute a download."""

import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPOSITORY = "Smartappli/AIMER_2027"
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


def operate(args, state, root, frozen):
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
