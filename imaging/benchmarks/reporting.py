"""Commit- and protocol-scoped records shared by the imaging benchmarks."""

import json
import os
import platform
import subprocess
import sys
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def commit_id():
    return (
        os.environ.get("BENCHMARK_COMMIT")
        or subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, text=True
        ).strip()
    )


def cpu_hardware(threads):
    cpu = platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", "unknown")
    if sys.platform == "linux":
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    return {
        "system": platform.system(),
        "arch": platform.machine(),
        "cpu": cpu,
        "runner": os.environ.get("RUNNER_ENVIRONMENT", "local"),
        "threads": threads,
    }


def previous(history, current):
    return next(
        (
            row
            for row in reversed(history)
            if row["protocol"] == current["protocol"] and row["commit"] != current["commit"]
        ),
        None,
    )


def append_record(history, current):
    return [
        row
        for row in history
        if (row["commit"], row["protocol"]) != (current["commit"], current["protocol"])
    ] + [current]
