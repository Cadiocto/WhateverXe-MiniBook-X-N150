#!/bin/bash
# Linux userspace only. Args: TL10 basekit/base, TL10 sources, TL11 candidate.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 LC_ALL=C
here=$(dirname "$(realpath "$0")")
orig=$here/../../tl09/active
headers=$(realpath "$1")/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate
before=$(realpath "$2")
after=$(realpath "$3")
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$out"
# Share the TL09 headers and transport fixture. Keep its regression suite intact.
sed '/^#include "retire.h"/,$d' "$orig/fixture.c" > prefix.inc
sed '/^#include "retire.inc"/,$d' "$orig/retire.h" >> prefix.inc
sed -n '/^static void prepare_ring(void)/,/^}/p' "$orig/retire.h" > setup.inc
for a in A0 A1; do
 for stage in before after; do
  (
    set -- "${!stage}/$a" "$headers" linuxkpi
    source <(sed '/^res=0/,$d' "$headers/../syntax.sh")
    echo "$stage $a"
    python3 -IB "$orig/parts.py" "$i"
    cfg=()
    if [[ $stage == after ]]; then cfg=(-DTL11); fi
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
