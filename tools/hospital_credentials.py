"""Encrypted credentials for a hospital installation, bound to its Compose project."""

import json
import os
import re
import secrets
import stat
import tempfile
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VAULT = "credentials.enc"
FORMAT = b"AIMER-HOSPITAL-V1\0"
SERVICE_KEYS = (
    "POSTGRES_PASSWORD",
    "DJANGO_SECRET_KEY",
    "RUSTFS_ACCESS_KEY",
    "RUSTFS_SECRET_KEY",
    "MEDICAL_GATEWAY_SECRET",
    "KNOWLEDGE_DB_PASSWORD",
    "QDRANT_API_KEY",
    "NEO4J_PASSWORD",
)
LEGACY_FILES = {
    "worker-token": "worker.token",
    "admin-password": "admin.password",
    "owner-password": "owner.password",
}


def key_path():
    value = os.environ.get("AIMER_INSTALLER_KEY_FILE")
    path = Path(value) if value is not None else Path.home() / ".aimer" / "installer.key"
    if not path.is_absolute():
        raise ValueError("AIMER_INSTALLER_KEY_FILE must be an absolute path")
    return path


def operator_key(*, create=False):
    key = key_path()
    if not key.exists() and create and "AIMER_INSTALLER_KEY_FILE" not in os.environ:
        key.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Publish a complete key without replacing keys created by another installer.
        # Python 3.15 creates a private ACL for a mode-0700 directory on Windows.
        with tempfile.TemporaryDirectory(dir=key.parent) as tmp:
            candidate = Path(tmp) / "key"
            fd = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(AESGCM.generate_key(bit_length=256))
            try:
                os.link(candidate, key)
            except FileExistsError:
                pass
    if not key.is_file() or key.is_symlink() or key.is_junction():
        raise ValueError("Restore the operator key or set AIMER_INSTALLER_KEY_FILE")
    if os.name == "posix" and stat.S_IMODE(key.stat().st_mode) & 0o077:
        raise ValueError("Restrict the operator key to its owner (mode 0600)")
    raw = key.read_bytes()
    if len(raw) != 32:
        raise ValueError("The installer key must contain exactly 32 raw bytes")
    return raw


def check_key_location(state, config):
    key = key_path().resolve()
    if key.is_relative_to(state.resolve()) or (
        config.get("data") and key.is_relative_to(Path(config["data"]).resolve())
    ):
        raise ValueError("Keep the operator key outside the installation and dataset directories")


def seal(state, config, values):
    nonce = secrets.token_bytes(12)
    cipher = AESGCM(operator_key(create=True)).encrypt(
        nonce, json.dumps(values).encode(), FORMAT + config["project"].encode()
    )
    fd, path = tempfile.mkstemp(dir=state)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(FORMAT + nonce + cipher)
        os.replace(path, state / VAULT)
    finally:
        Path(path).unlink(missing_ok=True)


def credentials(state, config):
    path = state / VAULT
    if not path.exists():
        raise ValueError("Run migrate-credentials for this existing installation before resuming")
    envelope = path.read_bytes()
    if not envelope.startswith(FORMAT) or len(envelope) < len(FORMAT) + 12 + 16:
        raise ValueError("Invalid hospital credential file")
    data = envelope[len(FORMAT) :]
    try:
        plain = AESGCM(operator_key()).decrypt(
            data[:12], data[12:], FORMAT + config["project"].encode()
        )
    except InvalidTag as exc:
        raise ValueError("The operator key or hospital credential file does not match") from exc
    values = json.loads(plain)
    validate_values(config, values)
    return values


def validate_values(config, values):
    required = (
        set(LEGACY_FILES) | set(SERVICE_KEYS)
        if config["mode"] == "standalone"
        else {"worker-token"}
    )
    if not isinstance(values, dict) or set(values) != required:
        raise ValueError("Incomplete hospital credentials")
    if any(not isinstance(v, str) or not v or not v.isprintable() for v in values.values()):
        raise ValueError("Hospital credential values must be nonempty and printable")


def migrate(state, config):
    """Retry safely if an earlier migration stopped after publishing the encrypted file."""
    check_key_location(state, config)
    standalone = config["mode"] == "standalone"
    env_path = state / "settings.env"
    public_lines = []
    remaining = {}
    remove = []
    for line in env_path.read_text(encoding="utf-8").splitlines(keepends=True):
        assignment = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.*)$", line)
        if assignment and (name := assignment[1]) in SERVICE_KEYS:
            value = assignment[2].strip()
            if re.fullmatch(r"'[^'\\]+'", value):
                value = value[1:-1]
            elif not re.fullmatch(r"[a-zA-Z0-9._:/+=,@!%~-]+", value):
                raise ValueError(f"Use a literal single-line value for {name} before migration")
            if name in remaining:
                raise ValueError(f"Check the legacy value of {name} before migration")
            remaining[name] = value
        else:
            public_lines.append(line)
    for name, filename in LEGACY_FILES.items():
        path = state / filename
        if path.exists():
            remaining[name] = path.read_text(encoding="utf-8").rstrip("\r\n")
            remove.append(path)
    if (state / VAULT).exists():
        values = credentials(state, config)
        if any(values.get(k) != v for k, v in remaining.items()):
            raise ValueError("Legacy credentials differ from the encrypted copy; migration stopped")
    else:
        values = remaining
        validate_values(config, values)
        if standalone and not (state / "workers.json").is_file():
            raise ValueError("The legacy installation is missing its worker map")
    workers = state / "workers.json"
    if workers.exists():
        expected = {config["site"].replace("-", "_"): values["worker-token"]}
        if json.loads(workers.read_text(encoding="utf-8")) != expected:
            raise ValueError("The legacy worker map differs from the enrolled hospital")
        remove.append(workers)
    if not (state / VAULT).exists():
        seal(state, config, values)
    if credentials(state, config) != values:
        raise ValueError("Unable to verify the migrated credentials")
    # Replace the environment file before removing originals. A retry authenticates the
    # published vault and verifies each remaining original before completing cleanup.
    if any(name in remaining for name in SERVICE_KEYS):
        fd, temporary = tempfile.mkstemp(dir=state)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.writelines(public_lines)
            os.replace(temporary, env_path)
        finally:
            Path(temporary).unlink(missing_ok=True)
    for path in remove:
        path.unlink()
