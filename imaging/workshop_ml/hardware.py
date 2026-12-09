"""Discover the devices visible inside this hospital worker's runtime."""

import importlib
import json
import os
import subprocess
import sys
from functools import cache
from pathlib import Path

import torch


def reading(backend, method, *args):
    try:
        return getattr(backend, method)(*args)
    except Exception:
        # Optional driver and telemetry packages have their own exception types.
        return None


@cache
def npu_backend():
    if not hasattr(torch, "npu"):
        try:
            importlib.import_module("torch_npu")
        except ImportError, OSError, RuntimeError:
            return None
    return getattr(torch, "npu", None)


@cache
def other_devices():
    devices = []
    try:
        from openvino import Core

        core = Core()
        for key in core.available_devices:
            if key.split(".")[0] == "NPU":
                name = reading(core, "get_property", key, "FULL_DEVICE_NAME") or "OpenVINO NPU"
                devices.append(("openvino", str(name)))
    except ImportError, OSError, RuntimeError:
        pass
    if sys.platform == "win32":
        query = (
            "Get-CimInstance Win32_PnPEntity -Filter \"Status='OK' AND "
            "(PNPClass='Display' OR PNPClass='ComputeAccelerator' OR PNPClass='NeuralProcessor')\""
            " | Select-Object Name,PNPClass | ConvertTo-Json -Compress"
        )
        try:
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", query],
                capture_output=True,
                timeout=8,
                check=True,
            )
            data = json.loads(result.stdout or b"[]")
            for entry in data if isinstance(data, list) else [data]:
                kind = "gpu" if entry["PNPClass"] == "Display" else "npu"
                devices.append((f"detected-{kind}", entry["Name"]))
        except OSError, ValueError, subprocess.SubprocessError, KeyError, TypeError:
            pass
    elif sys.platform.startswith("linux"):
        for kind, group, pattern, directory in (
            ("npu", "accel", "accel[0-9]*", "accel"),
            ("gpu", "drm", "renderD*", "dri"),
        ):
            for path in sorted((Path("/sys/class") / group).glob(pattern)):
                if not os.access(Path("/dev") / directory / path.name, os.R_OK | os.W_OK):
                    continue
                try:
                    vendor = (path / "device/vendor").read_text().strip()
                except OSError:
                    vendor = ""
                name = {"0x8086": "Intel", "0x10de": "NVIDIA", "0x1002": "AMD"}.get(vendor, "")
                devices.append((f"detected-{kind}", f"{name} {kind.upper()} {path.name}".strip()))
    return devices


def inventory():
    devices = [{"id": "cpu", "name": "CPU"}]
    minimum = max(0, int(os.getenv("WORKER_MIN_FREE_MIB", "512")))
    for kind, backend in (
        ("cuda", torch.cuda),
        ("xpu", getattr(torch, "xpu", None)),
        ("npu", npu_backend()),
    ):
        if not reading(backend, "is_available"):
            continue
        for index in range(min(32, reading(backend, "device_count") or 0)):
            name = reading(backend, "get_device_name", index) or kind.upper()
            device = {"id": f"{kind}:{index}", "name": str(name)[:96]}
            memory = reading(backend, "mem_get_info", index)
            if memory:
                free, total = (int(value) // 2**20 for value in memory)
                device.update(free_mib=free, total_mib=total, ready=free >= minimum)
            devices.append(device)
    if torch.backends.mps.is_available():
        devices.append(
            {"id": "mps", "name": reading(torch.backends.mps, "get_name") or "Apple GPU"}
        )
    # Driver discovery is informational. Only PyTorch runtimes can take a training lease.
    for kind in ("openvino", "detected-gpu", "detected-npu"):
        previous = [
            d["name"].lower()
            for d in devices[1:]
            if d["id"].startswith(("npu:", "openvino:")) == (kind != "detected-gpu")
        ]
        names = [
            name
            for source, name in other_devices()
            if source == kind and isinstance(name, str) and name.strip()
        ]
        for index, name in enumerate(names):
            vendor = next(
                (
                    v
                    for v in ("intel", "nvidia", "amd", "radeon", "ascend", "apple", "qualcomm")
                    if v in name.lower()
                ),
                "",
            )
            match = next(
                (
                    label
                    for label in previous
                    if label == name.lower() or (vendor and vendor in label)
                ),
                None,
            )
            if match is not None:
                previous.remove(match)
            else:
                devices.append({"id": f"{kind}:{index}", "name": name.strip()[:96]})
    return {"node": os.getenv("WORKER_NODE_ID", "local"), "devices": devices[:64]}


def slot_count(report):
    slots = sum(not d["id"].startswith(("openvino:", "detected-")) for d in report["devices"])
    return max(1, min(slots, os.process_cpu_count() or 1, int(os.getenv("WORKER_MAX_JOBS", "8"))))


def reset_peak(device):
    kind, _, index = device.partition(":")
    if kind != "mps":
        backend = npu_backend() if kind == "npu" else getattr(torch, kind, None)
        reading(backend, "reset_peak_memory_stats", int(index))


def accelerator_sample(device):
    if device == "cpu":
        return {}
    kind, _, index = device.partition(":")
    if kind == "mps":
        allocated = reading(torch.mps, "current_allocated_memory")
        utilization = peak = None
    else:
        backend = npu_backend() if kind == "npu" else getattr(torch, kind, None)
        allocated = reading(backend, "memory_allocated", int(index))
        peak = reading(backend, "max_memory_allocated", int(index))
        utilization = reading(backend, "utilization", int(index))
    sample = {}
    if allocated is not None:
        sample["accelerator_allocated_mib"] = round(allocated / 2**20, 2)
        if peak is not None:
            sample["accelerator_peak_mib"] = round(peak / 2**20, 2)
    if utilization is not None and 0 <= utilization <= 100:
        sample["accelerator_device_percent"] = round(utilization, 2)
    return sample
