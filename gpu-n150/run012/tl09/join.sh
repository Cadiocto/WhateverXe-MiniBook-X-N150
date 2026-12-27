#!/bin/bash
# Paired build only. Linux ld -r, no kernel load or native qualification.
set -euo pipefail
b=$(realpath "$1")
t=$(realpath "$2")
for p in default npe immu paired;do
    nm -g "$t/prof-$p/sunddi.o" > "$t/prof-$p/stock.nm"
    if grep -E 'i_ddi_npe_(map_as_v1|unload_v1)$' "$t/prof-$p/stock.nm";then exit 1;fi
done
for a in A0 A1;do
    rust="$b/rust/$a-private/x86_64-unknown-linux-gnu/debug/libdrm_module.a"
    for m in headless display;do
        driver=$(find "$b/$a/$m" -name i915_driver.o)
        target="$b/$a/$m.private.o"
        ld -r -o "$target" "$driver" "$rust" "$t/$a-driver.o"
        nm -g "$target" > "$target.nm"
        for sym in drm_illumos_gem_revoke_mappings i_ddi_npe_map_as_v1 i_ddi_npe_unload_v1 i_ddi_npe_retire_v2 i_ddi_npe_dma_free_checked;do
            [[ $(grep -c " T $sym$" "$target.nm") == 1 ]]
            if grep " U $sym$" "$target.nm"; then exit 1; fi
        done
        echo "$a $m private i915 driver TU + DRM Rust + Gate + PCI/DMA ld -r PASS"
        sha256sum "$target"
    done
done
