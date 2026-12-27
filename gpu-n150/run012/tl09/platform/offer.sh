#!/bin/bash
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath "$2")/retire
gate=$root/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate
sed '/^extern const void \*host_setup(/,$d' "$out/ram.c" >"$out/offer.c"
cat "$v/offer.c" >>"$out/offer.c"
for a in A0 A1;do
  for candidate in dev work;do (
    echo "$a $candidate"
    set -- "$root/$candidate/$a" "$gate" linuxkpi
    source <(sed '/^res=0/,$d' "$gate/../syntax.sh")
    build=(-DOLD_BUILD=0)
    if [[ $candidate == dev ]]; then build=(-DOLD -DOLD_BUILD=1); fi
    flags=(-fno-pie -ffunction-sections -fdata-sections -fsanitize=address,undefined -fno-sanitize-recover=all)
    gcc "${base[@]:1}" "${build[@]}" -DLKPI_NPE_RETIRE -DLKPI_NPE_CHECKED_FREE \
      '-DKBUILD_MODNAME="linuxkpi"' '-DKBUILD_BASENAME="lkpi_pci"' \
      -I"$l/src" "${end[@]}" -mcmodel=small "${flags[@]}" --param=asan-globals=0 \
      -Wno-format -Wno-unused-variable -Wno-unused-value -Wno-parentheses -c "$v/bar.c" -o "$out/bar.o"
    gcc -O2 -fno-strict-aliasing -fno-builtin "${flags[@]}" "${build[@]}" -no-pie -Wl,--gc-sections \
      "$out/offer.c" "$out/bar.o" -o "$out/offer"
    "$out/offer"
  );done
done
