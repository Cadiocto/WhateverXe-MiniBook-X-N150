#!/bin/bash
# Linux only. Input 1 is the TL06 restored workspace (not the result ZIP).
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
dev=$(realpath "$2")
out=$(realpath -m "$3")
d=$root/rest/work
mkdir "$out"
bash "$v/compile.sh" "$root/t5" "$d" "$dev" "$out/retire" retire
bash "$v/link.sh" "$root/rest/input" "$d" "$dev" "$out"
python3 -IB "$v/regress.py" "$v" "$out/retire" after
