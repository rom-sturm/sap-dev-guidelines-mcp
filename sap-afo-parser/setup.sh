#!/usr/bin/env bash
set -e

if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found." >&2
    exit 1
fi

PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
PY_MAJOR=$(python3 -c "import sys; print(sys.version_info.major)")
PY_MINOR=$(python3 -c "import sys; print(sys.version_info.minor)")
if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 10 ]; }; then
    echo "Error: Python 3.10+ required (found $PY_VER)." >&2
    exit 1
fi

echo "Setting up SAP AFO Parser with Python $PY_VER..."
python3 -m venv .venv
.venv/bin/pip install --upgrade pip --quiet
.venv/bin/pip install -r requirements.txt --quiet

echo ""
echo "Setup complete. Run:"
echo "  .venv/bin/python parse_afo.py <folder-with-xlsx-files>"
echo ""
echo "Run tests:"
echo "  .venv/bin/python -m pytest tests/ -v"
