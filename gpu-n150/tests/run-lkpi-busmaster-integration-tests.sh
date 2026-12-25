#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
if [ "$#" -ne 1 ]; then
    echo "usage: $0 <applied-pinned-source-root>" >&2
    exit 2
fi
python3 -B "$ROOT/tests/test_lkpi_busmaster_integration_patch.py" "$1" -v
