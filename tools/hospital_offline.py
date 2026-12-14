"""Transfer public service images between matching installations without site configuration."""

import hashlib
import hmac
import json
import re
import subprocess
from pathlib import Path

MANIFEST = "offline.json"
OVERRIDE = "offline.compose.json"
IMAGE = re.compile("sha256:[0-9a-f]{64}")


def arguments(commands):
    group = commands.add_parser("offline", help="Transfer the default Compose images")
    actions = group.add_subparsers(dest="operation", required=True)
    actions.add_parser("export", help="Export locally available images").add_argument(
        "directory_out", type=Path
    )
    load = actions.add_parser("import", help="Verify and load images for a newly prepared site")
    load.add_argument("directory_in", type=Path)
    load.add_argument("--sha256", required=True, help="Manifest hash delivered independently")


def tree(root, frozen):
    if frozen:
        return json.loads((root / "version.json").read_text(encoding="utf-8"))["tree"]
    return subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD^{tree}"], text=True
    ).strip()


def services(run, config):
    # Compose's complete model contains secrets. Only the image references leave this function.
    model = json.loads(run("--profile", "setup", "config", "--format", "json", capture=True))
    return {
        role: fields.get("image", f"{config['project']}-{role}")
        for role, fields in model["services"].items()
    }


def inspect(reference):
    response = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{.Id}} {{.Os}}/{{.Architecture}}", reference],
        check=True,
        capture_output=True,
        text=True,
    )
    identity, system = response.stdout.strip().split()
    if not IMAGE.fullmatch(identity) or not system.startswith("linux/"):
        raise ValueError("Expected a Linux Docker image")
    return identity, system


def tag(identity):
    return "aimer-offline:" + identity.removeprefix("sha256:")


def override(images):
    if not images or any(not IMAGE.fullmatch(value) for value in images.values()):
        raise ValueError("Invalid image IDs in the offline manifest")
    return {
        "services": {
            name: {"image": tag(value), "pull_policy": "never"} for name, value in images.items()
        }
    }


def validate(manifest, revision, roles):
    if manifest["version"] != 1 or manifest["tree"] != revision:
        raise ValueError("Use the installer revision that exported the offline images")
    if set(manifest["images"]) != set(roles):
        raise ValueError("Offline images do not match the selected installation mode")
    return override(manifest["images"])


def check_images(manifest, *, register=False):
    for identity in sorted(set(manifest["images"].values())):
        local = tag(identity)
        if register:
            # Loading IDs instead of repository names preserves the host's existing tags.
            if inspect(identity) != (identity, manifest["platform"]):
                raise ValueError("Docker image identity or architecture changed")
            existing = subprocess.check_output(
                ["docker", "image", "ls", "--no-trunc", "-q", "--filter", f"reference={local}"],
                text=True,
            ).strip()
            if existing and existing != identity:
                raise ValueError("A different local image already uses this offline tag")
            if not existing:
                subprocess.run(["docker", "image", "tag", identity, local], check=True)
        if inspect(local) != (identity, manifest["platform"]):
            raise ValueError("Reimport the verified offline images before starting")


def export(folder, revision, refs):
    records = {name: inspect(ref) for name, ref in refs.items()}
    systems = {system for _, system in records.values()}
    if len(systems) != 1:
        raise ValueError("Export requires images for one Linux architecture")
    images = {name: identity for name, (identity, _) in records.items()}
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    archive = folder / "images.tar"
    subprocess.run(
        ["docker", "image", "save", "--output", str(archive), *sorted(set(images.values()))],
        check=True,
    )
    with archive.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    document = json.dumps(
        {
            "version": 1,
            "tree": revision,
            "images": images,
            "platform": systems.pop(),
            "sha256": checksum,
        },
        sort_keys=True,
    ).encode()
    (folder / MANIFEST).write_bytes(document)
    print(
        f"Deliver this SHA-256 via a separate trusted channel: {hashlib.sha256(document).hexdigest()}"
    )


def load(folder, revision, refs, checksum, state, installer):
    document = (folder / MANIFEST).read_bytes()
    if not hmac.compare_digest(hashlib.sha256(document).hexdigest(), checksum):
        raise ValueError("Untrusted offline manifest")
    manifest = json.loads(document)
    model = validate(manifest, revision, refs)
    # Backups preserve the registration. A replacement Docker host still needs the images.
    registered = state / MANIFEST
    override_path = state / OVERRIDE
    repair = registered.exists() or override_path.exists()
    if repair and (
        not registered.is_file()
        or not override_path.is_file()
        or registered.read_bytes() != document
        or json.loads(override_path.read_bytes()) != model
    ):
        raise ValueError("Only the originally registered image set can be reimported")
    host = subprocess.check_output(
        ["docker", "version", "--format", "{{.Server.Os}}/{{.Server.Arch}}"], text=True
    ).strip()
    if host != manifest["platform"]:
        raise ValueError("This host does not match the exported Linux architecture")
    with (folder / "images.tar").open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != manifest["sha256"]:
            raise ValueError("The offline image archive failed verification")
        stream.seek(0)
        subprocess.run(["docker", "image", "load", "--quiet"], stdin=stream, check=True)
    check_images(manifest, register=True)
    if repair:
        print("Verified offline images available again. Existing registration preserved.")
        return
    installer.write_private(state / OVERRIDE, json.dumps(model))
    try:
        installer.write_private(state / MANIFEST, document.decode())
    except OSError:
        (state / OVERRIDE).unlink()
        raise
    print("Verified offline images registered. Run up to start the site.")


def operate(args, state, installer):
    config = json.loads((state / installer.CONFIG).read_text(encoding="utf-8"))
    if (state / "compose.local.yaml").exists():
        raise ValueError("Use the stock Compose configuration for offline transfer")
    run = installer.compose(state, config)
    refs = services(run, config)
    revision = tree(installer.INSTALLER_ROOT, installer.FROZEN)
    if args.operation == "export":
        folder = args.directory_out.expanduser().resolve()
        installer.recovery.separate_paths(state, folder, installer.INSTALLER_ROOT)
        installer.recovery.validate_state(state, folder, config, installer.vault)
        export(folder, revision, refs)
    else:
        folder = args.directory_in.expanduser().resolve()
        installer.recovery.separate_paths(state, folder, installer.INSTALLER_ROOT)
        installer.recovery.stopped(config["project"], [])
        load(folder, revision, refs, args.sha256, state, installer)
