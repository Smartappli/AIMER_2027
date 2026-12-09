#!/bin/sh
set -eu
cd "$(dirname "$0")"
if command -v uv >/dev/null 2>&1; then
    exec uv run --no-project --python 3.15.2 python tools/install_hospital.py gui
fi
if command -v python3.15 >/dev/null 2>&1; then
    exec python3.15 tools/install_hospital.py gui
fi
echo "Install uv or Python 3.15, then open this launcher again." >&2
exit 1
