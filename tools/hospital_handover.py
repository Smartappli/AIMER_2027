"""Private maintenance checkpoints and read-only inspection after an interrupted switch."""

import errno
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import UTC, datetime

FILENAME = "handover.json"
PHASES = {
    "backup",
    "restore",
    "validate",
    "start_candidate",
    "check_candidate",
    "candidate_checked",
    "stop_candidate",
    "restart_original",
    "original_checked",
}


def project(state):
    path = state / "hospital.json"
    if state.is_symlink() or state.is_junction() or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular hospital configuration")
    config = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(config, dict)
        or config.get("mode") not in {"node", "standalone"}
        or not isinstance(config.get("project"), str)
        or not re.fullmatch(r"aimer-[a-z0-9-]{1,50}-[a-f0-9]{8,32}", config["project"])
    ):
        raise ValueError("Invalid hospital project")
    return config


def identity(config):
    return hashlib.sha256(config["project"].encode("ascii")).hexdigest()


def sync_directory(directory):
    """Persist the rename as well as the file contents on supporting filesystems."""
    if os.name != "posix" or not hasattr(os, "O_DIRECTORY"):
        return
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    except OSError as exc:
        if exc.errno not in {errno.EINVAL, errno.ENOTSUP}:
            raise
        print("Directory sync unsupported. Check the journal after a host crash.", file=sys.stderr)
    finally:
        os.close(fd)


class Journal:
    def __init__(self, state, destination, commit):
        self.destination = destination
        self.source = identity(project(state))
        self.commit = commit
        self.candidate = None

    def record(self, phase):
        if phase not in PHASES:
            raise ValueError("Unknown handover phase")
        if phase == "validate":
            self.candidate = identity(project(self.destination / "site"))
            if self.candidate == self.source:
                raise ValueError("Recovery must use a separate project")
        entry = {
            "version": 1,
            "source": self.source,
            "candidate": self.candidate,
            "commit": self.commit,
            "phase": phase,
            "recorded_at": datetime.now(UTC).isoformat(),
        }
        with tempfile.NamedTemporaryFile(dir=self.destination, delete_on_close=False) as output:
            output.write(json.dumps(entry).encode("ascii"))
            output.flush()
            os.fsync(output.fileno())
            output.close()
            os.replace(output.name, self.destination / FILENAME)
        sync_directory(self.destination)

    def rollback(self, phase):
        # A full disk must not prevent stopping a failed candidate or checking the original.
        try:
            self.record(phase)
        except OSError:
            print("Cannot record recovery progress. Inspect both projects.", file=sys.stderr)

    def checked_candidate(self):
        config = project(self.destination / "site")
        if identity(config) != self.candidate or self.candidate == self.source:
            raise ValueError("The recovery project changed during the handover")
        return config


def activity(config, recovery):
    try:
        if recovery.docker("ps", "-q", "--filter", f"label={recovery.PROJECT}={config['project']}"):
            return "active"
        recovery.source_volumes(config)
        return "inactive"
    except OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError:
        return "unknown"


def inspect(state, destination, recovery):
    """Report observations only. A checkpoint is neither authorization nor a health probe."""
    source = project(state)
    path = destination / FILENAME
    if path.is_symlink() or not path.is_file():
        raise ValueError("No handover record. Inspect both projects before restarting")
    entry = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(entry, dict)
        or entry.get("version") != 1
        or entry.get("source") != identity(source)
        or not isinstance(entry.get("phase"), str)
        or entry["phase"] not in PHASES
        or not isinstance(entry.get("commit"), str)
        or not re.fullmatch("[0-9a-f]{40}", entry["commit"])
        or not isinstance(entry.get("recorded_at"), str)
        or datetime.fromisoformat(entry["recorded_at"]).tzinfo != UTC
    ):
        raise ValueError("Invalid handover record for this project")
    original = activity(source, recovery)
    candidate = "unknown"
    try:
        clone = project(destination / "site")
        if identity(clone) == entry.get("candidate") and clone["project"] != source["project"]:
            candidate = activity(clone, recovery)
    except OSError, ValueError:
        pass
    consistent = (entry["phase"], original, candidate) in {
        ("candidate_checked", "inactive", "active"),
        ("original_checked", "active", "inactive"),
    }
    return {
        "commit": entry["commit"],
        "phase": entry["phase"],
        "recorded_at": entry["recorded_at"],
        "original": original,
        "candidate": candidate,
        "consistent": consistent,
    }
