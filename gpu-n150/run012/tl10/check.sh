#!/bin/bash
# Linux. BASE contains inputs, dev (TL07), work (TL09), historical repo.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 PYTHONDONTWRITEBYTECODE=1
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath -m "$2")
inp=$(realpath "$3")
mkdir "$out"
check=$out/view
mkdir "$check"
for name in inputs dev repo; do ln -s "$root/$name" "$check/$name"; done
python3 -IB "$v/stage.py" "$root/work" "$check/work"
bash "$v/platform/before.sh" "$root" "$out/control"
bash "$v/gt/check.sh" "$root" "$check/work"
# The only change to TL09's test runner is selecting the TL10 FMA pin.
# Keep the original TL09 directory as argv[0] for all relative paths.
old="$v/../tl09/check.sh"
test "$(grep -c 'v/platform/fma.sh' "$old")" = 1
bash -c "$(sed 's@v/platform/fma.sh@v/../tl10/platform/fma.sh@' "$old")" "$old" \
    "$check" "$out/tests" "$inp/headers.tar.xz" "${4:-}"
bash "$v/platform/check.sh" "$check" "$out/tests/gate"
bash "$v/gem/check.sh" "$check/work" "$out/tests/gate/retire" "$inp/c893" "$root/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate" "$out/gem"
bash "$v/first/check.sh" "$out/check3"
echo "TL10 Linux. No access to GPU or firmware. HOLD."
