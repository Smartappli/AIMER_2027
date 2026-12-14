"""Cold snapshots of a stock Compose installation. Always restore to a fresh project."""

import hashlib
import hmac
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

RESTIC = (
    "restic/restic:0.20.0@sha256:93999df80d4ac6cb148e82d2ef1fe6a81996f17ff535e772723538211b31555a"
)
REQUIRED = {
    "postgres-data",
    "rustfs-data",
    "knowledge-postgres-data",
    "knowledge-graph",
    "knowledge-vectors",
    "workspace-vectors",
}
OPTIONAL = {"knowledge-ollama", "knowledge-pdfs"}
PROJECT = "com.docker.compose.project"
VOLUME = "com.docker.compose.volume"
TAG = "aimer-hospital-v1"
MOUNT_MARKER = ".aimer-mount"


def check_mounts(state, config, *, preserve=False):
    """Keep local bind sources nonempty without ever synthesizing a lost registry."""
    names = ["trust"]
    if not config.get("data"):
        names.append("data")
    if config["mode"] == "standalone":
        names.append("keys")
    for name in names:
        folder = state / name
        if folder.is_symlink() or folder.is_junction() or not folder.is_dir():
            raise ValueError(
                f"Missing or unsafe installation directory '{name}'. "
                "Stop services and recover the original directory from a verified backup."
            )
    if preserve:
        for name in names:
            marker = state / name / MOUNT_MARKER
            if not marker.exists() and not marker.is_symlink():
                with marker.open("x", encoding="ascii") as stream:
                    stream.write("AIMER local mount\n")


def arguments(commands):
    for name, help_text in (
        ("backup", "Back up a stopped installation to a new directory"),
        ("restore", "Recover a verified backup into a new installation directory"),
    ):
        commands.add_parser(name, help=help_text).add_argument("repository", type=Path)


def docker(*args, password=None):
    process = subprocess.run(["docker", *args], input=password, capture_output=True, check=False)
    if process.returncode:
        # Restic errors may contain private file names. Keep them out of terminal logs.
        raise ValueError(f"Docker {args[0]} failed (exit {process.returncode})")
    return process.stdout.decode("utf-8").strip()


def restic(repo, key, *args, mounts=(), writing=False):
    # The password travels on stdin. Docker inspect and the shell see no secret.
    password = hmac.new(key, b"AIMER restic repository v1", hashlib.sha256).hexdigest()
    flags = [] if writing else ["--no-lock"]
    mount = f"type=bind,src={repo.as_posix()},dst=/repo"
    if not writing:
        mount += ",readonly"
    try:
        return docker(
            "run",
            "--rm",
            "-i",
            "--network",
            "none",
            "--read-only",
            "--tmpfs",
            "/tmp",
            "--security-opt",
            "no-new-privileges",
            "--mount",
            mount,
            *mounts,
            RESTIC,
            "--repo",
            "/repo",
            "--password-file",
            "/dev/stdin",
            "--no-cache",
            *flags,
            *args,
            password=(password + "\n").encode("ascii"),
        )
    except ValueError as exc:
        raise ValueError(
            f"Restic {args[0]} failed. Check the operator key, repository, Docker mounts "
            "and free space"
        ) from exc


def validate_layout(config, names):
    if config["mode"] == "node" and not names:
        return
    if config["mode"] != "standalone" or not REQUIRED <= set(names) <= REQUIRED | OPTIONAL:
        raise ValueError("Missing or unsupported persistent volumes for this installation")


def stopped(project, volumes):
    filters = ["--filter", f"label={PROJECT}={project}"]
    if docker("ps", "-q", *filters):
        raise ValueError("Stop all project services before making a cold backup")
    if volumes and docker(
        "ps", "-q", *[part for name in volumes for part in ("--filter", f"volume={name}")]
    ):
        raise ValueError("A container still uses an installation volume")


def source_volumes(config):
    project = config["project"]
    names = docker("volume", "ls", "-q", "--filter", f"label={PROJECT}={project}").splitlines()
    result = {}
    if names:
        for volume in json.loads(docker("volume", "inspect", *names)):
            label = volume["Labels"][VOLUME]
            if label == "pdf-socket":
                continue  # transient Unix socket, recreated by Compose
            if (
                volume["Name"] != f"{project}_{label}"
                or volume["Driver"] != "local"
                or volume.get("Options")
            ):
                raise ValueError("Only standard local Compose volumes are supported")
            result[label] = volume["Name"]
    validate_layout(config, result)
    stopped(project, result.values())
    return result


def mounts_for(state, volumes, *, restoring=False):
    prefix, flags = ("/out", []) if restoring else ("", ["readonly"])
    mounts = ["--tmpfs", "/out"] if restoring else []
    for kind, source, target in [
        ("bind", state.as_posix(), "/state"),
        *(("volume", name, f"/volumes/{label}") for label, name in sorted(volumes.items())),
    ]:
        mount = [f"type={kind}", f"src={source}", f"dst={prefix}{target}", *flags]
        if kind == "volume":
            mount.append("volume-nocopy")
        mounts.extend(("--mount", ",".join(mount)))
    return mounts


def snapshot(repo, key):
    restic(repo, key, "check", "--read-data")
    entries = json.loads(restic(repo, key, "snapshots", "--json"))
    if len(entries) != 1 or entries[0].get("tags") != [TAG]:
        raise ValueError("Expected one AIMER hospital snapshot")
    entry = entries[0]
    identifier = entry["id"]
    if not re.fullmatch("[0-9a-f]{64}", identifier):
        raise ValueError("Invalid snapshot ID")
    paths = set(entry["paths"])
    labels = {path.removeprefix("/volumes/") for path in paths if path.startswith("/volumes/")}
    if paths != {"/state", *(f"/volumes/{label}" for label in labels)}:
        raise ValueError("Unexpected snapshot layout")
    config = json.loads(restic(repo, key, "dump", identifier, "/state/hospital.json"))
    validate_layout(config, labels)
    return identifier, config, labels


def separate_paths(state, repo, root):
    if any("," in str(path) or path.is_relative_to(root) for path in (state, repo)):
        raise ValueError("Use paths outside the checkout without commas")
    if state.is_relative_to(repo) or repo.is_relative_to(state):
        raise ValueError("Keep the installation and backup directories separate")


def validate_state(state, repo, config, vault):
    site = config["site"]
    if not re.fullmatch(r"[a-z0-9-]{1,50}", site) or not re.fullmatch(
        rf"aimer-{site}-[a-f0-9]{{8,32}}", config["project"]
    ):
        raise ValueError("Invalid hospital project")
    if any(
        (state / name).is_symlink() for name in ("hospital.json", "credentials.enc", "settings.env")
    ):
        raise ValueError("Recovery requires regular installation files")
    if (state / "compose.local.yaml").exists():
        raise ValueError("Custom Compose mounts require a site-specific backup plan")
    vault.check_key_location(state, config)
    if vault.key_path().resolve().is_relative_to(repo):
        raise ValueError("Keep the operator key separate from the backup")
    if config.get("data"):
        data = Path(config["data"]).resolve()
        if state.is_relative_to(data) or repo.is_relative_to(data):
            raise ValueError("Keep the installation and backup outside external datasets")


def backup(state, repo, vault):
    config = json.loads((state / "hospital.json").read_text(encoding="utf-8"))
    validate_state(state, repo, config, vault)
    check_mounts(state, config)
    vault.credentials(state, config)
    key = vault.operator_key()
    volumes = source_volumes(config)
    repo.mkdir(mode=0o700, parents=True, exist_ok=False)
    store = repo / "store"
    store.mkdir(mode=0o700)
    restic(store, key, "init", writing=True)
    restic(
        store,
        key,
        "backup",
        "--host",
        "aimer",
        "--tag",
        TAG,
        "--exclude",
        "/state/installer.lock",
        "/state",
        *(f"/volumes/{label}" for label in sorted(volumes)),
        mounts=mounts_for(state, volumes),
        writing=True,
    )
    stopped(config["project"], volumes.values())
    check_mounts(state, config)
    identifier, saved, labels = snapshot(store, key)
    if saved != config or labels != set(volumes):
        raise ValueError("Backup verification failed")
    # Restic reads volumes with their original UIDs. Give only the newly created
    # encrypted store back to the local operator for off-host copying.
    if sys.platform == "linux" and os.getuid():
        docker(
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--security-opt",
            "no-new-privileges",
            "--mount",
            f"type=bind,src={store.as_posix()},dst=/repo",
            "--entrypoint",
            "chown",
            RESTIC,
            "-Rh",
            f"{os.getuid()}:{os.getgid()}",
            "/repo",
        )
    # An interrupted or partially successful backup must never look complete.
    with (repo / "complete").open("x", encoding="ascii") as marker:
        marker.write(identifier + "\n")
    print(f"Verified cold backup {identifier}. Keep the operator key separately.")


def create_volumes(project, labels, created):
    if docker("volume", "ls", "-q", "--filter", f"name=^{project}_"):
        raise ValueError("The recovery project already has volumes")
    for label in sorted(labels):
        name = f"{project}_{label}"
        docker(
            "volume",
            "create",
            "--label",
            f"{PROJECT}={project}",
            "--label",
            f"{VOLUME}={label}",
            name,
        )
        created[label] = name


def restore(state, repo, vault):
    if state.exists():
        raise ValueError("Restore requires a new installation directory")
    if not (repo / "complete").is_file():
        raise ValueError("Backup has no completion marker")
    key = vault.operator_key()
    store = repo / "store"
    identifier, config, labels = snapshot(store, key)
    if (repo / "complete").read_text(encoding="ascii").strip() != identifier:
        raise ValueError("The completed snapshot ID does not match")
    validate_state(state, repo, config, vault)
    project = f"aimer-{config['site']}-{secrets.token_hex(12)}"
    state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    volumes: dict[str, str] = {}
    with tempfile.TemporaryDirectory(dir=state.parent) as tmp:
        staging = Path(tmp) / "installation"
        staging.mkdir(mode=0o700)
        try:
            create_volumes(project, labels, volumes)
            restic(
                store,
                key,
                "restore",
                identifier,
                "--target",
                "/out",
                "--verify",
                mounts=mounts_for(staging, volumes, restoring=True),
            )
            if json.loads((staging / "hospital.json").read_text(encoding="utf-8")) != config:
                raise ValueError("The recovered installation does not match the snapshot")
            validate_state(staging, repo, config, vault)
            values = vault.credentials(staging, config)
            check_mounts(staging, config, preserve=True)
            config["project"] = project
            vault.seal(staging, config, values)
            (staging / "hospital.json").write_text(
                json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            if state.exists():
                raise ValueError("Recovery destination already exists")
            staging.rename(state)
        except BaseException:
            if volumes:
                docker("volume", "rm", *volumes.values())
            raise
    print("Verified restore to a new project. Check external dependencies before running up.")
