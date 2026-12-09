#!/bin/sh
set -eu
cd "$(dirname "$0")"
if command -v uv >/dev/null 2>&1; then
    exec uv run --locked --no-dev --python 3.15.2 python tools/install_hospital.py gui
fi
if command -v python3.15 >/dev/null 2>&1; then
    python3.15 -c 'from cryptography.hazmat.primitives.ciphers.aead import AESGCM' 2>/dev/null || {
        echo "Install uv, or install the cryptography package for Python 3.15, then reopen the installer." >&2
        exit 1
    }
    exec python3.15 tools/install_hospital.py gui
fi
echo "Install uv or Python 3.15, then open this launcher again." >&2
exit 1
