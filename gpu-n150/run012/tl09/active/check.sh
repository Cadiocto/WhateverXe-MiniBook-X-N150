#!/bin/bash
# Linux only. One fresh scratch directory per run. No device or VM.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
headers=$root/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$out"
for a in A0 A1; do
 for stage in dev work;do
  (
    set -- "$root/$stage/$a" "$headers" linuxkpi
    source <(sed '/^res=0/,$d' "$headers/../syntax.sh")
    echo "$stage $a"
    python3 -IB "$here/parts.py" "$i"
    cfg=()
    if [[ $stage == work ]];then cfg=(-DAFTER);fi
    gcc "${base[@]:1}" "${end[@]}" "${cfg[@]}" -mcmodel=small -fno-pie -ffunction-sections -fdata-sections \
      -fsanitize=undefined,address -fno-sanitize-recover=all --param=asan-globals=0 \
      -Wno-format -Wno-unused-variable -Wno-unused-value -Wno-parentheses \
      -DI915 '-DKBUILD_MODNAME="i915"' '-DKBUILD_BASENAME="i915_driver"' \
      -I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$i" \
      -I"$u/illumos" -I"$out" -include "$u/config.h" "$here/fixture.c" -no-pie -Wl,--gc-sections -o exercise
    timeout 20 ./exercise
  )
 done
done
