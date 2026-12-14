"""Preflight for a new installation. Do not initialize a project, read credentials or pull images."""

import json
import os
import shutil
import socket
import ssl
import subprocess
from pathlib import Path

MIB = 1024**2
ENDPOINTS = ("registry-1.docker.io", "ghcr.io", "pypi.org")


def arguments(commands):
    doctor = commands.add_parser("doctor", help="Check a new destination before setup")
    doctor.add_argument("--node", action="store_true", help="Skip portal ports for a worker")
    doctor.add_argument("--port", type=int, default=8000)
    doctor.add_argument("--gateway-port", type=int, default=8002)
    doctor.add_argument("--min-disk-mib", type=int, default=0, help="Local free space policy")
    doctor.add_argument("--min-memory-mib", type=int, default=0, help="Docker memory policy")
    doctor.add_argument("--online", action="store_true", help="Test direct HTTPS to build sources")
    doctor.add_argument("--json", action="store_true", help="Emit a machine-readable report")


def docker(*args):
    return subprocess.run(
        ["docker", *args], check=True, capture_output=True, text=True, timeout=15
    ).stdout.strip()


def tls(host):
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.create_connection((host, 443), timeout=5) as conn:
        with context.wrap_socket(conn, server_hostname=host):
            pass


def diagnose(state, root, args):
    checks = []

    def record(name, ok, detail):
        checks.append({"check": name, "ok": ok, "detail": detail})

    if min(args.min_disk_mib, args.min_memory_mib) < 0:
        raise ValueError("Resource thresholds cannot be negative")
    parent = state
    while not parent.exists() and parent != parent.parent:
        parent = parent.parent
    ready = (
        not state.is_relative_to(root)
        and not state.exists()
        and parent.is_dir()
        and os.access(parent, os.W_OK | os.X_OK)
    )
    record(
        "destination",
        ready,
        "New destination" if ready else "Choose a new writable directory outside the checkout",
    )
    try:
        free = shutil.disk_usage(parent).free // MIB
        record(
            "disk", free >= args.min_disk_mib, f"{free} MiB free, policy {args.min_disk_mib} MiB"
        )
    except OSError:
        record("disk", False, "Cannot read free space on the destination filesystem")

    if not args.node:
        ports = (args.port, args.gateway_port)
        if ports[0] == ports[1] or not all(1 <= port <= 65535 for port in ports):
            record("ports", False, "Select two distinct TCP ports from 1 to 65535")
        else:
            for name, port in zip(("portal", "gateway"), ports, strict=True):
                try:
                    with socket.socket() as sock:
                        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                        sock.bind(("127.0.0.1", port))
                    record(name, True, f"127.0.0.1:{port} available")
                except OSError:
                    record(name, False, f"Cannot bind 127.0.0.1:{port}, select another port")

    try:
        version = docker("compose", "version", "--short")
        record("compose", bool(version), version or "Check the Compose plugin")
    except OSError, subprocess.SubprocessError:
        record("compose", False, "Install the Docker CLI and the Compose plugin")
    try:
        info = json.loads(docker("info", "--format", "{{json .}}"))
        memory = int(info["MemTotal"]) // MIB
        linux = info["OSType"] == "linux"
        runtimes = info.get("Runtimes") or {}
        record("engine", linux, "Linux containers" if linux else "Select Linux containers")
        record(
            "memory",
            memory >= args.min_memory_mib,
            f"{memory} MiB, policy {args.min_memory_mib} MiB",
        )
        hints = [runtime for runtime in ("nvidia", "amd", "intel") if runtime in runtimes]
        hints.extend(dev for dev in ("/dev/dri", "/dev/accel", "/dev/kfd") if Path(dev).exists())
        record(
            "accelerators",
            None,
            ", ".join(hints) or "No runtime or device hint. CPU is the default",
        )
    except OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError:
        record("engine", False, "Start Docker and check access to the Linux engine")
    if args.online:
        for host in ENDPOINTS:
            try:
                tls(host)
                record(host, True, "TLS handshake succeeded")
            except OSError:
                record(host, False, "Check DNS, direct HTTPS and CA trust")
    else:
        record("network", None, "Skipped. Use --online for direct TLS tests")
    return checks


def report(state, root, args):
    checks = diagnose(state, root, args)
    success = all(row["ok"] is not False for row in checks)
    if args.json:
        print(json.dumps({"ok": success, "checks": checks}))
    else:
        labels = {True: "OK", False: "FAIL", None: "INFO"}
        for row in checks:
            print(f"[{labels[row['ok']]}] {row['check']}  {row['detail']}")
    if not success:
        raise SystemExit(1)
