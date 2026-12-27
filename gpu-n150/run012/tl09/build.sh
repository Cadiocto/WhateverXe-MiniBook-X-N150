#!/bin/bash
# Linux object and private ABI checks only. No installation or kernel execution.
set -euo pipefail
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath -m "$2")
cargo=$(realpath "$3")
mkdir "$out"
tool=$root/inputs/tools
h=$tool/rest/work/r/work/r/work/restored/run/TL01/tools/gate
gcc --version
ld --version
bash "$v/rust.sh" "$root" "$root/work" "$cargo" "$out/rust"
for a in A0 A1;do
    python3 -IB "$tool/rest/input/checks/remap-objects.py" "$root/work/$a" "$h" "$out/$a"
    rust=$out/rust/$a/x86_64-unknown-linux-gnu/debug/libdrm_module.a
    nm -g --defined-only "$rust" >"$out/$a/rust.nm" 2>"$out/$a/nm-diagnostics"
    [[ $(grep -c ' T drm_illumos_gem_revoke_mappings$' "$out/$a/rust.nm") == 1 ]]
    for m in linuxkpi headless display;do
        f=$out/$a/$m.host.o
        find "$out/$a/$m" -name '*.o'|LC_ALL=C sort|xargs ld -r -o "$f"
        sha256sum "$f"
        nm -u "$f" >"$f.imports"
        nm -g --defined-only "$f" >"$f.exports"
        if [[ $m == linuxkpi ]]; then
            if grep 'i_ddi_npe_' "$f.imports"; then exit 1; fi
            echo "$a stock no private nexus imports"
        else
            grep ' U drm_illumos_gem_revoke_mappings$' "$f.imports"
            # Each standalone kernel module has its own _init/_info/_fini.
            # Resolve the actual consumer TU against Rust, not two modules
            # in one ELF. Keep the two full-module symbol lists separate.
            driver=$(find "$out/$a/$m" -name i915_driver.o)
            ld -r -o "$f.paired" "$driver" "$rust"
            nm -g "$f.paired" >"$f.paired.nm"
            [[ $(grep -c ' T drm_illumos_gem_revoke_mappings$' "$f.paired.nm") == 1 ]]
            echo "$a $m paired C and Rust symbol PASS"
        fi
    done
done
