#!/bin/bash
# Linux only. Arguments: output of tl09/rust.sh, stock and paired matrix
# directories with A0 and A1 subdirectories, then a new output directory.
set -euo pipefail
export LC_ALL=C
v=$(dirname "$(realpath "$0")")/..
[[ $# == 4 && $(uname -sm) == 'Linux x86_64' ]]
rust=$(realpath "$1")
stock=$(realpath "$2")
paired=$(realpath "$3")
dest=$(realpath -m "$4")
mkdir "$dest"

check() {
    awk -v sym="$2" -v kind="$3" -v count="$4" '
        $NF==sym { any++; if ($(NF-1)==kind) good++ }
        END { exit !(any+0==count && good+0==count) }' "$1" ||
        { echo "$1 expected $4 $3 $2" >&2; exit 1; }
}

for a in A0 A1; do
    for variant in stock paired; do
        suffix=''
        need=0
        if [[ $variant == paired ]]; then
            suffix='-private'
            need=1
        fi
        root="${!variant}/$a"
        src="$root/linuxkpi/uts/common/io/linuxkpi/src"
        lib="$rust/$a$suffix/x86_64-unknown-linux-gnu/debug/libdrm_module.a"
        base="$dest/$a-$variant"
        python3 -IB "$v/linux/drm_abi.py" "$variant" --rust "$lib"
        nm -g "$src/lkpi_drm.o" > "$base.drm"
        check "$base.drm" drm_illumos_npe_register U "$need"
        ld -r -Map="$base.map" -o "$base.o" "$src/lkpi_pci.o" "$src/lkpi_drm.o" "$lib"
        nm -g "$base.o" > "$base.nm"
        for sym in drm_illumos_npe_register drm_illumos_gem_private_{init,ready,finish}; do
            check "$base.nm" "$sym" T 1
        done
        for sym in lkpi_npe_{gem_current,bind,unbind,probe,probe_check3,probe_owner,submit,shutdown,quiesce,probe_epoch,unbinding,cutoff,remove_result} lkpi_pci_{private_drm,publish_private}; do
            check "$base.nm" "$sym" T "$need"
        done
        for sym in i_ddi_npe_{map_as_v1,unload_v1} mod_{hold,rele}_dev_by_major; do
            check "$base.nm" "$sym" U "$need"
        done
        for mode in headless display; do
            nm -g "$root/$mode/uts/intel/io/i915n/illumos/i915_illumos.o" > "$base.$mode"
            nm -g "$root/$mode/contrib/linux/drivers/gpu/drm/i915/i915_driver.o" > "$base.$mode.driver"
            expected=0
            if [[ $mode == headless ]]; then expected=$need; fi
            for sym in lkpi_npe_bind lkpi_npe_unbind; do
                check "$base.$mode" "$sym" U "$expected"
            done
            for sym in lkpi_npe_{gem_current,cutoff,quiesce,probe_epoch,probe_owner,unbinding,remove_result}; do
                check "$base.$mode.driver" "$sym" U "$expected"
            done
        done
        echo "PASS Linux $a $variant PCI + DRM + Rust partial link and i915n bindings"
    done
done
