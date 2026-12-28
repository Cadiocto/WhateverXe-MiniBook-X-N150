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
unit=usr/src/contrib/linux/drivers/gpu/drm/i915/i915_irq.c
stub="$root/usr/src/uts/intel/io/i915n/illumos/i915_nodisplay.c"
mkdir -p "$(dirname "$unit")"
cp "$root/$unit" "$unit"
if git apply -R --check "$here/gse.diff" 2>/dev/null; then
    git apply -R "$here/gse.diff"
else
    git apply --check "$here/gse.diff"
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
    if (( AFTER )); then git apply --whitespace=error-all "$here/gse.diff"; fi
    {
        echo u32
        sed -n '/^gen11_gu_misc_irq_ack(/,/^}/p' "$stub"
        echo void
        sed -n '/^intel_display_irq_postinstall(/,/^}/p' "$stub"
        sed -n '/^void gen2_irq_init(/,/^}/p; /^static void gen11_irq_postinstall(/,/^}/p' "$unit"
    } > gse.inc
    compile headless "$here/gse.c" test.o paired
    gcc -no-pie test.o -o test
    ./test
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
echo "$(basename "$root") private GU Misc GSE IER 0x08000000 -> 0, IMR 0xf7ffffff -> 0xffffffff, epochs 1 and UINT64_MAX. Epoch 0 unchanged. Other 3 object files identical. RAM only."
