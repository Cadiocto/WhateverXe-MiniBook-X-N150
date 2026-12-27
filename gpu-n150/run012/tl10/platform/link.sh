#!/bin/bash
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0
root=$(realpath "$1")
out=$(realpath "$2")
bridge=$(realpath "$3")
gate=$root/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate
for a in A0 A1;do (
    echo "$a $(git hash-object "$root/work/$a/usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c")"
    set -- "$root/work/$a" "$gate" linuxkpi
    source <(sed '/^res=0/,$d' "$gate/../syntax.sh")
    flags=(-fno-pie -ffunction-sections -fdata-sections -fsanitize=address,undefined -fno-sanitize-recover=all)
    gcc "${base[@]:1}" -DOLD_BUILD=0 -DLKPI_NPE_RETIRE -DLKPI_NPE_CHECKED_FREE \
      '-DKBUILD_MODNAME="linuxkpi"' '-DKBUILD_BASENAME="lkpi_pci"' \
      -I"$l/src" "${end[@]}" -mcmodel=small "${flags[@]}" --param=asan-globals=0 \
      -Wno-format -Wno-unused-variable -Wno-unused-value -Wno-parentheses -c "$bridge" -o "$out/bar.o"
    gcc -O2 -Werror -fno-strict-aliasing -fno-builtin "${flags[@]}" -no-pie -Wl,--gc-sections \
      "$out/test.c" "$out/bar.o" -o "$out/transfer"
    "$out/transfer"
);done
