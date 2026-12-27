#!/bin/bash
# Exercise the TL11 private consumer. Run the same failure
# schedule on the candidate's actual submission and PCI code too.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 LC_ALL=C
v=$(dirname "$(realpath "$0")")
old="$v/../../tl07/pci"
root=$(realpath "$1")
gate=$(realpath "$2")/usr/src
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$out"
cat "$old/cfg.c" "$v/absent.c" > cfg.c
for a in A0 A1; do
    src="$root/$a/usr/src"
    l="$src/uts/common/io/linuxkpi"
    # Reuse only the pinned flags and include directories.
    source <(sed -n '/^base=(/,/^base+=(--param=asan-globals=0)/p' "$old/check.sh")
    [[ " ${base[*]} " == *" -fsanitize=address,undefined "* ]]
    file="$l/src/lkpi_pci.c"
    echo "$a candidate PCI $(git hash-object "$file")"
    [[ $(git hash-object "$file") == c1b9037930adc0f816cdb68b6df6762ffbd4785c ]]
    gcc "${base[@]}" -Wno-parentheses -Wno-unused-variable -Wno-unused-value -DI915 \
        -I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$i" -I"$u/illumos" \
        -include "$u/config.h" -c "$old/submission.c" -o i915.o
    gcc "${base[@]}" -DLKPI_NPE_RETIRE -no-pie -Wl,--gc-sections cfg.c i915.o -o exercise
    timeout 15 ./exercise fixed
done
