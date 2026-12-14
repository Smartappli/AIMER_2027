"""Loopback-only interface for the hospital installer. All assets are served locally."""

import json
import os
import secrets
import subprocess
import threading
import webbrowser
from argparse import Namespace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
from pathlib import Path
from typing import NotRequired, TypedDict

vault = import_module(
    f"{__package__}.hospital_credentials" if __package__ else "hospital_credentials"
)
doctor = import_module(f"{__package__}.hospital_doctor" if __package__ else "hospital_doctor")
ASSETS = Path(__file__).with_name("hospital_ui")
FILES = {
    "/": ("index.html", "text/html"),
    "/ui.css": ("ui.css", "text/css"),
    "/ui.js": ("ui.js", "text/javascript"),
    "/messages.json": ("messages.json", "application/json"),
}


def root_aliases(paths):
    aliases = {}
    for path in paths:
        if not path.is_absolute() or not path.is_dir():
            raise ValueError("AIMER_INSTALLER_ROOTS must list existing absolute directories")
        root = path.resolve(strict=True)
        aliases[path] = aliases[root] = root
    if not aliases:
        raise ValueError("AIMER_INSTALLER_ROOTS must list existing absolute directories")
    return aliases


def allowed_roots():
    configured = os.environ.get("AIMER_INSTALLER_ROOTS")
    paths = (
        (Path.home(),)
        if configured is None
        else (Path(part) for part in configured.split(os.pathsep) if part)
    )
    return root_aliases(paths)


def directory(value, roots):
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Choose an absolute path inside an approved installation directory")
    for alias, root in roots.items():
        if not path.is_relative_to(alias):
            continue
        # Follow links in existing parents even for an installation that has yet to be created.
        resolved = os.path.realpath(path, strict=os.path.ALLOW_MISSING)
        if Path(resolved) == vault.key_path().resolve():
            raise ValueError("The operator key is reserved for the installer")
        if Path(resolved) == root:
            return root
        if resolved.startswith(os.path.join(root, "")):
            return Path(resolved)
    raise ValueError("Choose a path inside an approved installation directory")


def browse(value, certificates, roots):
    approved = tuple(dict.fromkeys(roots.values()))
    here = directory(value, roots) if value else approved[0]
    root = next(r for r in approved if here.is_relative_to(r))
    while not here.is_dir() and here != root:
        here = here.parent
    entries = []
    operator_key = vault.key_path().resolve()
    for path in here.iterdir():
        if (
            path == operator_key
            or path.name.startswith(".")
            or path.is_symlink()
            or path.is_junction()
        ):
            continue
        if path.is_dir():
            entries.append({"name": path.name, "path": str(path), "dir": True})
        elif certificates and path.suffix.lower() in {".pem", ".crt", ".cer"} and path.is_file():
            entries.append({"name": path.name, "path": str(path), "dir": False})
    return {
        "path": str(here),
        "parent": str(here if here == root else here.parent),
        "roots": [str(r) for r in approved],
        "entries": sorted(entries, key=lambda x: (not x["dir"], x["name"].casefold())),
    }


class InstallationStatus(TypedDict):
    status: str
    phases: list[str]
    mode: NotRequired[str]
    site: NotRequired[str]
    directory: NotRequired[str]
    url: NotRequired[str]
    medical: NotRequired[bool]
    error: NotRequired[str]


class Installation:
    def __init__(self, configure, operate, workshop_url, roots, software=None):
        self.roots = roots
        self.software = software or Path(__file__).resolve().parents[1]
        self.configure = configure
        self.operate = operate
        self.workshop_url = workshop_url
        self.lock = threading.Lock()
        self.result: InstallationStatus = {"status": "idle", "phases": []}

    def snapshot(self):
        with self.lock:
            return {**self.result, "phases": list(self.result["phases"])}

    def phase(self, step):
        with self.lock:
            self.result["phases"].append(step)

    def preflight(self, data, state):
        if data["mode"] not in {"standalone", "node"}:
            raise ValueError("Check a new portal or compute node")
        # The browser can neither request network probes nor supply Docker arguments.
        args = Namespace(
            node=data["mode"] == "node",
            port=int(data.get("port", 8000)),
            gateway_port=int(data.get("gateway_port", 8002)),
            min_disk_mib=0,
            min_memory_mib=0,
            online=False,
        )
        rows = doctor.diagnose(state, self.software, args)
        return [row["check"] for row in rows if row["ok"] is False]

    def inspect(self, data):
        state = directory(data["directory"], self.roots)
        with self.lock:
            if self.result["status"] == "running":
                raise ValueError("An installation is already in progress")
            return {"failed": self.preflight(data, state)}

    def start(self, data):
        state = directory(data["directory"], self.roots)
        mode = data["mode"]
        if mode not in {"standalone", "node", "resume"}:
            raise ValueError("Choose a supported installation mode")
        prepare = data.get("prepare") is True
        medical = mode == "resume" and data.get("medical") is True
        with self.lock:
            if self.result["status"] == "running":
                raise ValueError("An installation is already in progress")
            if mode != "resume":
                if not prepare and (failed := self.preflight(data, state)):
                    return failed
                args = Namespace(
                    command=mode,
                    **{
                        k: data.get(k, "")
                        for k in (
                            "site",
                            "name",
                            "domain",
                            "owner_email",
                            "admin_email",
                            "portal",
                            "node_id",
                        )
                    },
                    token_file=None,
                    data_dir=directory(data["data_dir"], self.roots)
                    if data.get("data_dir")
                    else None,
                    ca_file=directory(data["ca_file"], self.roots) if data.get("ca_file") else None,
                    port=int(data.get("port", 8000)),
                    gateway_port=int(data.get("gateway_port", 8002)),
                )
                self.configure(state, args, supplied_token=data.get("token", ""))
            conf = json.loads((state / "hospital.json").read_text(encoding="utf-8"))
            if medical and conf["mode"] != "standalone":
                raise ValueError("Check medical storage on the portal host")
            self.result = {
                "status": "prepared" if prepare else "running",
                "phases": ["configured"],
                "mode": conf["mode"],
                "site": conf["site"],
                "directory": str(state),
                "url": self.workshop_url(conf),
                "medical": medical,
            }
        if not prepare:
            threading.Thread(
                target=self.install, args=(state, medical), name="hospital-install"
            ).start()
        return []

    def install(self, state, medical):
        try:
            self.operate(state, "check" if medical else "up", medical=medical, progress=self.phase)
        except Exception as error:
            # Docker writes its diagnostic to the operator's terminal. Never echo command arguments.
            if isinstance(error, subprocess.CalledProcessError):
                message = f"Docker (exit {error.returncode})"
            else:
                message = (
                    str(error) if isinstance(error, (OSError, ValueError)) else type(error).__name__
                )
            with self.lock:
                self.result["status"] = "failed"
                self.result["error"] = message
        else:
            with self.lock:
                self.result["status"] = "ready"


def make_server(configure, operate, workshop_url, *, roots=None, software=None):
    roots = allowed_roots() if roots is None else root_aliases(roots)
    session = secrets.token_urlsafe(32)
    installation = Installation(configure, operate, workshop_url, roots, software)

    class Handler(BaseHTTPRequestHandler):
        server: ThreadingHTTPServer
        timeout = 15

        def log_message(self, *_):
            pass

        def send(self, code, body, mime="application/json"):
            if mime == "application/json" and not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def allowed(self, write=False):
            host = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != host or (
                write and self.headers.get("Origin") != "http://" + host
            ):
                self.send(403, {})
                return False
            if self.path.startswith("/api/") and not secrets.compare_digest(
                self.headers.get("Authorization", "").encode(), ("Bearer " + session).encode()
            ):
                self.send(403, {})
                return False
            return True

        def do_GET(self):
            if not self.allowed():
                return
            if self.path in FILES:
                name, mime = FILES[self.path]
                self.send(200, (ASSETS / name).read_bytes(), mime)
            elif self.path == "/api/status":
                self.send(200, installation.snapshot())
            elif self.path == "/api/defaults":
                self.send(
                    200, {"directory": str(next(iter(roots.values())) / "AIMER" / "hospital")}
                )
            else:
                self.send(404, {})

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 1 <= length <= 16384:
                    self.send(400, {})
                    return
                body = self.rfile.read(length)
                if self.headers.get_content_type() != "application/json":
                    self.send(400, {})
                    return
                if not self.allowed(write=True):
                    return
                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError("Invalid request")
                if self.path == "/api/browse":
                    self.send(
                        200, browse(data.get("path", ""), data.get("certificates") is True, roots)
                    )
                elif self.path == "/api/preflight":
                    self.send(200, installation.inspect(data))
                elif self.path == "/api/install":
                    if failed := installation.start(data):
                        self.send(409, {"failed": failed})
                    else:
                        self.send(202, installation.snapshot())
                else:
                    self.send(404, {})
            except (OSError, ValueError, KeyError, TypeError) as error:
                self.send(
                    400,
                    {
                        "error": str(error),
                        "code": getattr(error, "code", None),
                        "field": getattr(error, "field", None),
                    },
                )

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    return server, f"http://127.0.0.1:{server.server_port}/#{session}"


def launch(configure, operate, workshop_url, *, software):
    server, link = make_server(configure, operate, workshop_url, software=software)
    with server:
        print(
            f"Open this private link on the installation host:\n{link}\nKeep this terminal open.",
            flush=True,
        )
        webbrowser.open(link)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
