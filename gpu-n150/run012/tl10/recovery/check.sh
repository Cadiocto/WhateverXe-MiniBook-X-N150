#!/usr/bin/env bash
# Linux lab only. Input: offline archive of c893 source text.
set -euo pipefail
test "$#" -eq 1
archive=$(realpath "$1")
cd "$(dirname "$0")"
python3 --version
gcc -dumpfullversion
python3 -IB test_records.py
python3 -IB check.py "$archive"
