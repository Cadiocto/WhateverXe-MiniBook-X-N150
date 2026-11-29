#!/usr/bin/bash
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "$0")" && pwd)
command -v python3 >/dev/null 2>&1 || {
    echo "BUNDLE_VERIFY=FAIL: Python 3 standard library is required" >&2
    exit 2
}
python3 "$ROOT/verify-run207-offline-bundle.py" "$ROOT"
echo "BUNDLE_VERIFY=PASS"
