#!/bin/bash
# Linux RAM only, no device access. Arguments: A0/A1 parent, Gate headers.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
headers=$(realpath "$2")
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$out"
res=0
for a in A0 A1; do
  (
    set -- "$root/$a" "$headers" linuxkpi
    source <(sed '/^res=0/,$d' "$headers/../syntax.sh")
    for profile in stock checked; do
      defs=()
      if [[ $profile == checked ]]; then
        defs=(-DLKPI_NPE_RETIRE -DLKPI_NPE_CHECKED_FREE)
      fi
      gcc "${base[@]:1}" "${end[@]}" "${defs[@]}" '-DKBUILD_MODNAME="linuxkpi"' '-DKBUILD_BASENAME="lkpi_dma"' \
        -I"$l/src" -mcmodel=small -fno-pie -ffunction-sections -fdata-sections \
        -fsanitize=undefined,address -fno-sanitize-recover=all --param=asan-globals=0 \
        -Wno-format -Wno-unused-variable -Wno-unused-value -Wno-parentheses -no-pie \
        "$here/coherent.c" -Wl,--gc-sections -o exercise || exit 2
      echo "$a $profile"
      timeout 10 ./exercise || res=1
    done
    exit "$res"
  ) || res=$?
done
exit "$res"
