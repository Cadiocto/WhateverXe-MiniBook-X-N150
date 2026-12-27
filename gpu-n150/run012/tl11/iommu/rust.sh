#!/bin/bash
# Linux only. Arguments: integrate.sh output, tl09/rust.sh output, new dir.
# Execute the actual Rust ABI with a single-threaded, RAM-only DDI.
set -euo pipefail
export LC_ALL=C
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' ]]
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")/view
gate=$root/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate
rust=$(realpath "$2")
out=$(realpath -m "$3")
mkdir "$out"
for a in A0 A1; do
    (
        set -- "$root/work/$a" "$gate" linuxkpi
        source <(sed '/^res=0/,$d' "$gate/../syntax.sh")
        # Same fixture for both archives. LKPI_NPE_RETIRE declares the
        # entry point even when testing the stock archive's refusal.
        gcc "${base[@]:1}" -DLKPI_NPE_RETIRE -DLKPI_NPE_CHECKED_FREE \
            '-DKBUILD_MODNAME="linuxkpi"' '-DKBUILD_BASENAME="lkpi_drm"' \
            -I"$l/src" "${end[@]}" -mcmodel=small -fno-pie -ffunction-sections \
            -fdata-sections -Wno-format -Wno-unused-variable -Wno-unused-value \
            -Wno-parentheses -c "$v/rust-gem.c" -o "$out/$a.o"
    )
    for mode in stock paired;do
        suffix=''
        if [[ $mode == paired ]];then suffix=-private;fi
        lib=$rust/$a$suffix/x86_64-unknown-linux-gnu/debug/libdrm_module.a
        dest=$out/$a-$mode
        sha256sum "$lib"
        ld -r -u main --gc-sections -Map="$dest.map" -o "$dest.o" "$out/$a.o" "$lib"
        # Reserve the ELF process startup names for the host C runtime.
        # Only the temporary relocatable test object is changed.
        objcopy --localize-symbol=_init --localize-symbol=_fini "$dest.o" "$dest.host"
        gcc -O2 -Wall -Werror -fno-strict-aliasing -no-pie -Wl,--gc-sections \
            -o "$dest" "$dest.host" "$v/rust-ddi.c"
        nm -g "$dest" > "$dest.nm"
        for sym in __drm_dev_alloc drm_illumos_npe_register drm_gem_object_put \
            drm_illumos_gem_private_{init,ready,finish};do
            test "$(grep -c " T $sym$" "$dest.nm")" = 1
        done
        timeout 30 "$dest" ordinary
        if [[ $mode == paired ]];then timeout 30 "$dest" failtask;fi
        timeout 30 "$dest" "$mode"
    done
done
