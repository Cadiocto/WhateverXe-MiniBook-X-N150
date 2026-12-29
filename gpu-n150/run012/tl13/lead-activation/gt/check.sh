#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Read one pinned source. Only patch a new scratch copy. No device access.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?staged Paired A0 or A1 root before this patch}")
unit=usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_gt.c
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir -p "$(dirname "$unit")"
cp "$root/$unit" "$unit"
check_sha() { echo "$1  $unit" | sha256sum --quiet -c -; }
check_sha 6cad4a80548ce91382abe9ea0ca33dea064e3343495b78ccf1f742711020b375
cp "$unit" original
git init -q
for state in prior fixed; do
    if [[ $state == fixed ]]; then
        git apply --whitespace=error-all "$d/root-gt.diff"
        check_sha 185678954c127011cde85ec71e725a1cdb6dc54a1f60da197369711ca4053b7a
    fi
    sed -n '/^int intel_root_gt_init_early(/,/^}/p' "$unit" >body.inc
    test "$(grep -c '^int intel_root_gt_init_early(' body.inc)" = 1
    for mode in paired-headless paired-display stock-headless stock-display; do
        flags=(-D__illumos__)
        if [[ $mode == paired-* ]]; then flags+=(-DIMMU_NPE_RETIRE); fi
        if [[ $mode == *-display ]]; then flags+=(-DI915N_DISPLAY); fi
        cc=(-std=gnu11 -Wall -Wextra -Werror -O1 -fno-omit-frame-pointer
            -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie -I.
            "${flags[@]}" "$d/gt.c")
        gcc "${cc[@]}" -E -P >"$mode-$state.i"
        gcc "${cc[@]}" -o check
        if [[ $mode == paired-headless ]]; then
            ./check "$state"
        else
            ./check prior >/dev/null
            if [[ $state == fixed ]]; then
                cmp "$mode-prior.i" "$mode-fixed.i"
                echo "$mode preprocessed fixture unchanged"
            fi
        fi
    done
done
git apply -R "$d/root-gt.diff"
cmp original "$unit"
echo 'PASS reverse. Host fixture only. No driver loading, MMIO or hardware activation.'
