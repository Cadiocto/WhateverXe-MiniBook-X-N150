#!/bin/bash
# Linux only. Use TL07 Gate test output, without changing its generated code.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 LC_ALL=C
here=$(dirname "$(realpath "$0")")
dev=$(realpath "$1")
headers=$(realpath "$2")
ram=$(realpath "$3")/retire/ram.c
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
[[ $(grep -c '^extern const void \*host_setup(' "$ram") == 1 ]]
sed '/^extern const void \*host_setup(/,$d' "$ram" >"$out/gate.c"
cat "$here/gate.c" >>"$out/gate.c"
cd "$out"
flags=(-mcmodel=small -fno-pie -ffunction-sections -fdata-sections
  -fsanitize=undefined,address -fno-sanitize-recover=all)
for a in A0 A1; do
  (
    set -- "$dev/$a" "$headers" linuxkpi
    source <(sed '/^res=0/,$d' "$headers/../syntax.sh")
    ccargs=("${base[@]:1}" "${end[@]}" "${flags[@]}" --param=asan-globals=0 -Wno-format -Wno-unused-variable -Wno-unused-value -Wno-parentheses)
    gcc "${ccargs[@]}" -DI915 '-DKBUILD_MODNAME="i915"' '-DKBUILD_BASENAME="i915_driver"' \
      -I"$src/contrib/linux/include" -I"$src/contrib/linux/include/uapi" -I"$i" \
      -I"$u/illumos" -include "$u/config.h" -c "$here/../../tl07/pci/submission.c" -o i915.o
    for mode in stock private; do
      pci=(); control=()
      if [[ $mode == private ]]; then
        pci=(-DLKPI_NPE_RETIRE -DLKPI_NPE_CHECKED_FREE)
        control=(-DWITH_NEXUS)
      fi
      gcc "${ccargs[@]}" "${pci[@]}" '-DKBUILD_MODNAME="linuxkpi"' '-DKBUILD_BASENAME="lkpi_pci"' \
        -I"$l/src" -c "$here/pci.c" -o pci.o
      gcc "${flags[@]}" "${control[@]}" -std=gnu11 -O2 -fno-strict-aliasing -fno-builtin \
        -no-pie -Werror -I"$here" gate.c pci.o i915.o -Wl,--gc-sections,--wrap=i_ddi_npe_retire_v2 -o exercise
      echo "$a $mode"
      timeout 30 ./exercise
    done
  )
done
