#!/bin/bash
set -euo pipefail
python3 -B ../lane-b/logging.py "$1"
python3 -B ../lane-b/diagnostics.py "$1"
python3 -B ../lane-b/mutations.py "$1"
cd ../post36
bash tests/compile.sh "$1" click
