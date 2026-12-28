#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# CPU reproduction. Never map registers or modify the staged sources.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?A0 or A1}")
sdk=$(realpath "${2:?illumos headers}")
run=$(realpath "$here/../..")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
unit=usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_stolen.c
stub="$root/usr/src/uts/intel/io/i915n/illumos/i915_nodisplay.c"
mkdir -p "$(dirname "$unit")"
cp "$root/$unit" "$unit"
cp "$root/${unit%/*}/"*.h "${unit%/*}/"
if git apply -R --check "$here/reserve.diff" 2>/dev/null; then
    git apply -R "$here/reserve.diff"
else
    git apply --check "$here/reserve.diff"
fi
cat >cc <<'CC'
#!/bin/bash
exec gcc "$@" -DAFTER="$AFTER" -I"$PWD" -ffile-prefix-map="$PWD"=/test
CC
chmod +x cc
compile() {
    CC="$PWD/cc" bash "$run/tl11/linux/compile.sh" "$root" "$sdk" "$1" "$2" "$3" i915 "$4" > cc.log 2>&1 ||
        { tail -50 cc.log; exit 1; }
}
for AFTER in 0 1; do
    export AFTER
    if (( AFTER )); then git apply --whitespace=error-all "$here/reserve.diff"; fi
    {
        if (( AFTER )); then
            sed -n '/^static int check3_stolen_init(/,/^#endif/{ /^#endif/!p; }' "$unit"
        fi
        echo 'struct intel_memory_region *'
        sed -n '/^i915_gem_stolen_smem_setup(/,/^}/p' "$unit"
    } > reserve.inc
    gcc -I. -D__illumos__ -DIMMU_NPE_RETIRE -DAFTER="$AFTER" -Wall -Werror \
        -fsanitize=address,undefined -no-pie "$here/reserve.c" -o sample
    ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 ./sample
    for mode in headless display; do
        for profile in paired stock; do
            compile "$mode" "$PWD/$unit" "$profile-$mode-$AFTER.o" "$profile"
        done
    done
done
for pair in stock-headless stock-display paired-display; do
    cmp "$pair-0.o" "$pair-1.o"
done
if cmp -s paired-headless-0.o paired-headless-1.o; then exit 1; fi
echo "$(basename "$root") private DSM: foreign 32 MiB at 0x1a0000000 -> empty, allocation refused even after epoch ends. Other three objects unchanged. RAM only."
