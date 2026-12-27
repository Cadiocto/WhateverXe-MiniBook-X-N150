#!/bin/bash
# Linux-only joined RAM execution. Arguments: TL11 integration, its isolation
# test directory, console.sh output, NEW directory.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
gate=$(realpath "$2")
console=$(realpath "$3")
out=$(realpath -m "$4")
mkdir "$out"
python3 -IB "$v/chain.py" "$gate" "$console" "$out"
cp "$gate/pcie.c" "$out/pcie.c"
p="$v/../../tl10/platform"
# Reuse the pinned two-variant LinuxKPI compile and sanitizer settings.
test "$(grep -cF '"$out/test.c" "$out/bar.o"' "$p/link.sh")" = 1
bash -c "$(sed 's|"$out/test.c" "$out/bar.o"|"$out/test.c" "$out/video.c" "$out/pcie.c" "$out/bar.o"|' "$p/link.sh")" \
    "$p/link.sh" "$root/view" "$out" "$p/recipient.c"
