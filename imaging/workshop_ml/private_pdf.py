"""Bounded private PDF extraction over a local Unix socket."""

import os
import signal
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_PDF_BYTES = 24 * 1024**2
MAX_REPLY = 12 * 1024**2
SOCKET_PATH = "/run/aimer-pdf/parser.sock"


def extract(raw):
    if not raw.startswith(b"%PDF-") or len(raw) > MAX_PDF_BYTES:
        raise ValueError("Invalid PDF input")
    # Native development also runs PDFium with an isolated interpreter and no service credentials.
    environment = {
        k: os.environ[k]
        for k in ("SYSTEMROOT", "WINDIR", "TMP", "TEMP", "TMPDIR")
        if k in os.environ
    }
    result = subprocess.run(
        [sys.executable, "-I", str(Path(__file__).with_name("pdf_text.py").resolve())],
        input=raw,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        cwd=tempfile.gettempdir(),
        env=environment,
        timeout=40,
        check=True,
    )
    if len(result.stdout) > MAX_REPLY:
        raise ValueError("PDF extraction exceeds reply budget")
    return result.stdout


def read_frame(stream, limit):
    header = stream.read(4)
    if len(header) != 4:
        raise OSError("Incomplete PDF service reply")
    length = int.from_bytes(header, "big")
    if not 0 < length <= limit:
        raise ValueError("Invalid PDF frame length")
    data = stream.read(length)
    if len(data) != length:
        raise OSError("Incomplete PDF frame")
    return data


def request(socket_path, raw):
    if not hasattr(socket, "AF_UNIX"):
        raise OSError("Unix sockets are unavailable on this host")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(48)
        client.connect(socket_path)
        client.sendall(len(raw).to_bytes(4, "big"))
        client.sendall(raw)
        with client.makefile("rb") as stream:
            return read_frame(stream, MAX_REPLY)


def deadline(signum, frame):
    raise TimeoutError("PDF request exceeded its deadline")


def serve():
    if sys.platform != "linux":
        raise RuntimeError("The PDF service requires Linux")
    signal.signal(signal.SIGALRM, deadline)
    path = Path(SOCKET_PATH)
    path.unlink(missing_ok=True)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(SOCKET_PATH)
        path.chmod(0o660)
        server.listen(8)
        while True:
            client, _ = server.accept()
            with client:
                try:
                    signal.alarm(45)
                    client.settimeout(42)
                    with client.makefile("rb") as stream:
                        raw = read_frame(stream, MAX_PDF_BYTES)
                    result = extract(raw)
                    client.sendall(len(result).to_bytes(4, "big"))
                    client.sendall(result)
                except ValueError, subprocess.SubprocessError:
                    try:
                        client.sendall(bytes(4))
                    except OSError:
                        pass
                except OSError:
                    pass
                finally:
                    signal.alarm(0)


if __name__ == "__main__":
    serve()
