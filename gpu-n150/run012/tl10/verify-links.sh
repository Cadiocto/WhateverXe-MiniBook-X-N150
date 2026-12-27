#!/bin/bash
# Linux only. Keep the module entry points in separate ELF files.
set -euo pipefail
v=$(dirname "$(realpath "$0")")
stock=$(realpath "$1")
paired=$(realpath "$2")
t=$(realpath "$3")
bash "$v/../tl09/join.sh" "$stock" "$t"
(
    cd "$t/gate/retire"
    ld -r npe.o immu_dvma.o devcfg.o driver.o immu_regs.o immu_qinv.o sunddi.o -o gate-with-npe.o
    nm -g gate-with-npe.o > gate-with-npe.nm
    for name in i_ddi_npe_{bar_v1,offer_v1,retire_v2,dma_free_checked,retire_pin_locked,map_as_v1,unload_v1} npe_display_transfer immu_retire_batch immu_retire_confirm; do
        [[ $(grep -c " T $name$" gate-with-npe.nm) == 1 ]]
        if grep " U $name$" gate-with-npe.nm; then exit 1; fi
        grep " T $name$" gate-with-npe.nm
    done
)
for a in A0 A1; do
    if grep 'lkpi_npe_\(prepare\|accept\|cancel\)$' "$stock/$a/linuxkpi.host.o.exports"; then exit 1; fi
    for m in headless display; do
        rust="$stock/rust/$a-private/x86_64-unknown-linux-gnu/debug/libdrm_module.a"
        target="$paired/$a/$m.consumer.o"
        ld -r -o "$target" "$(find "$paired/$a/$m" -name i915_driver.o)" "$rust" "$t/$a-driver.o"
        nm -g "$target" > "$target.nm"
        for sym in drm_illumos_gem_revoke_mappings i_ddi_npe_{map_as_v1,unload_v1,retire_v2,dma_free_checked};do
            [[ $(grep -c " T $sym$" "$target.nm") == 1 ]]
            if grep " U $sym$" "$target.nm"; then exit 1; fi
        done
        echo "$a $m paired headers + private Rust + Gate/PCI consumer resolution PASS"
        sha256sum "$target"
    done
done
