#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PYTHON_BIN=${PINDOU_PYTHON:-python3}

unset PYTHONPATH
unset PYTHONHOME

exec "$PYTHON_BIN" "$SCRIPT_DIR/pindou_generate.py" "$@"
