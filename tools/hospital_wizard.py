"""Loopback-only interface for the hospital installer. All assets are served locally."""

import json
import os
import secrets
import subprocess
import sys
import threading
import webbrowser
from argparse import Namespace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import NotRequired, TypedDict

ASSETS = Path(__file__).with_name("hospital_ui")
FILES = {
    "/": ("index.html", "text/html"),
    "/ui.css": ("ui.css", "text/css"),
    "/ui.js": ("ui.js", "text/javascript"),
    "/messages.json": ("messages.json", "application/json"),
}


def directory(value):
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError("Choose an absolute path on the installation host")
    return path.resolve()


def browse(value, certificates):
    here = directory(value) if value else Path.home()
    while not here.is_dir() and here != here.parent:
        here = here.parent
    entries = []
    for path in here.iterdir():
        if path.name.startswith("."):
            continue
        if path.is_dir():
            entries.append({"name": path.name, "path": str(path), "dir": True})
        elif certificates and path.suffix.lower() in {".pem", ".crt", ".cer"} and path.is_file():
            entries.append({"name": path.name, "path": str(path), "dir": False})
    if sys.platform == "win32":
        roots = os.listdrives()
    else:
        roots = ["/"]
    return {
        "path": str(here),
        "parent": str(here.parent),
        "roots": roots,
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
    def __init__(self, configure, operate, workshop_url):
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

    def start(self, data):
        state = directory(data["directory"])
        mode = data["mode"]
        if mode not in {"standalone", "node", "resume"}:
            raise ValueError("Choose a supported installation mode")
        prepare = data.get("prepare") is True
        medical = mode == "resume" and data.get("medical") is True
        with self.lock:
            if self.result["status"] == "running":
                raise ValueError("An installation is already in progress")
            if mode != "resume":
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
                    data_dir=directory(data["data_dir"]) if data.get("data_dir") else None,
                    ca_file=directory(data["ca_file"]) if data.get("ca_file") else None,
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


def make_server(configure, operate, workshop_url):
    session = secrets.token_urlsafe(32)
    installation = Installation(configure, operate, workshop_url)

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
                self.send(200, {"directory": str(Path.home() / "AIMER" / "hospital")})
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
                    self.send(200, browse(data.get("path", ""), data.get("certificates") is True))
                elif self.path == "/api/install":
                    installation.start(data)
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


def launch(configure, operate, workshop_url):
    server, link = make_server(configure, operate, workshop_url)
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
