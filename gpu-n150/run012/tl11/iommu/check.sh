#!/bin/bash
# Linux-only compile and execution from the actual paired Gate preprocessor
# outputs and current A0/A1 sources. No IOMMU hardware or GPU is touched.
# Arguments: TL11 integration directory and a new output directory.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
python3 -IB "$v/fixture.py" "$root/tests/gate/retire" "$out/test.c"
p="$v/../../tl10/platform"
python3 -IB "$p/locks.py" "$out/test.c"
test "$(grep -cF '"$out/test.c" "$out/bar.o"' "$p/link.sh")" = 1
bash -c "$(sed 's|"$out/test.c" "$out/bar.o"|"$out/test.c" "$out/pcie.c" "$out/bar.o"|' "$p/link.sh")" \
    "$p/link.sh" "$root/view" "$out" "$p/recipient.c"
