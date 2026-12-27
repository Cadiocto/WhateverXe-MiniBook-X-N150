#!/bin/bash
# Linux only. Usage: bash check.sh BASE CANDIDATE [before]
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
candidate=$(realpath "$2")
headers=$root/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$out"
# Keep the original setup, transport doubles and PCI ticket counters.
sed '/^#include "sends.inc"/,$d' "$here/../../tl09/active/fixture.c" > prefix.inc
for a in A0 A1; do
 for stage in before after; do
  if [[ ${3:-} == before && $stage == after ]]; then continue; fi
  (
    cfg=()
    if [[ $stage == after ]]; then cfg=(-DTL10); tree=$candidate; else tree=$root/work; fi
    set -- "$tree/$a" "$headers" linuxkpi
    source <(sed '/^res=0/,$d' "$headers/../syntax.sh")
    echo "$stage $a"
    python3 -IB "$here/parts.py" "$i"
    gcc "${base[@]:1}" "${end[@]}" "${cfg[@]}" -DAFTER -mcmodel=small -fno-pie -ffunction-sections -fdata-sections \
      -fsanitize=undefined,address -fno-sanitize-recover=all --param=asan-globals=0 \
      -Wno-format -Wno-unused-variable -Wno-unused-value -Wno-parentheses \
      -DI915 '-DKBUILD_MODNAME="i915"' '-DKBUILD_BASENAME="i915_driver"' \
      -I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$i" \
      -I"$u/illumos" -I"$out" -include "$u/config.h" "$here/fixture.c" -no-pie -Wl,--gc-sections -o exercise
    timeout 20 ./exercise
  )
 done
done
