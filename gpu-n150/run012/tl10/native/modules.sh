#!/usr/bin/bash
# Future offline OpenIndiana build workspace only. No CI, no install targets.
# Inputs: new prepared payload, private SDK directory, new output, Cargo cache.
set -euo pipefail
[[ $(uname -s) == SunOS && $(uname -p) == i386 && $# == 4 ]] || exit 2
export PATH=/usr/gcc/14/bin:/opt/onbld/bin/i386:/opt/onbld/bin:/usr/gnu/bin:/usr/bin:/usr/sbin
absdir(){ (cd "$1" && pwd -P); }
pair=$(absdir "$1")
sdk=$(absdir "$2")
export CARGO_HOME=$(absdir "$4")
[[ $pair != / && $sdk != / && $sdk != /usr && $sdk != /usr/include ]]
cd "$pair"
sha256sum --quiet -c inputs.sha256
profile=$(python3 - <<'PY'
import json
p=json.load(open('profile.json'))
if not p['gate_files_checked'] or p['profile'] not in ('stock','paired'):
    raise SystemExit('prepare with verified --c893 first')
print(p['profile'])
PY
)
export DDI_MAPFILE="$sdk/gate/usr/src/uts/common/mapfiles/ddi.mapfile"
export GPU_PROVIDER_ROOT="$sdk/gate/proto/root_i386" SYSINC="$sdk/include"
[[ -s $DDI_MAPFILE && -d $GPU_PROVIDER_ROOT/kernel && -d $SYSINC/sys ]]
[[ $3 == /* ]]
mkdir "$3"
out=$(absdir "$3")
# The SDK is generated separately. Do not mix provider and header profiles.
cmp profile.json "$sdk/profile.json"
(cd "$sdk" && sha256sum --quiet -c sdk.sha256)
if [[ $profile == paired ]]; then
    cmp gate/usr/src/uts/common/sys/ddi_impldefs.h "$SYSINC/sys/ddi_impldefs.h"
    python3 - "$sdk/gate" <<'PY'
import sys,pathlib,json,hashlib
for f,(_,sha) in json.load(open('profile.json'))['overlay'].items():
    if hashlib.sha256((pathlib.Path(sys.argv[1])/f).read_bytes()).hexdigest()!=sha:
        raise SystemExit('mismatched provider source '+f)
PY
    /usr/gnu/bin/nm -g --defined-only "$GPU_PROVIDER_ROOT"/platform/i86pc/kernel/amd64/unix         "$GPU_PROVIDER_ROOT"/kernel/amd64/genunix > "$out/kernel.nm"
    /usr/gnu/bin/nm -g --defined-only "$GPU_PROVIDER_ROOT/platform/i86pc/kernel/drv/amd64/npe" > "$out/npe.nm"
    for s in i_ddi_npe_{retire_v2,dma_free_checked,bar_v1,offer_v1,retire_pin_locked,map_as_v1,unload_v1} immu_retire_batch immu_retire_confirm; do
        [[ $(grep -c " T $s$" "$out/kernel.nm") == 1 ]]
    done
    grep ' T npe_display_transfer$' "$out/npe.nm"
fi
export PATH=$CARGO_HOME/bin:$PATH CARGO_NET_OFFLINE=true RUST_TOOLCHAIN=nightly-2026-04-16
export DMAKE_MAX_JOBS=2 CARGO_BUILD_JOBS=2 LD=/usr/bin/ld CC=/usr/gcc/14/bin/gcc
export CARGO_FLAGS=--locked
if [[ $profile == paired ]]; then export CARGO_FLAGS='--locked --features npe-revoke'; fi
build_module(){
    /usr/bin/dmake setup "$@"
    /usr/bin/dmake build-all BUILD_STATE=.build 'COMPILE=$(COMPILE.tu)' 'DEPFLAGS=-MD -MF' "$@"
}
for a in A0 A1; do
    (
        export CODEMGR_WS=$pair/$a REPO=$pair/$a LINUX=$pair/$a/usr/src/contrib/linux
        export ROOT=$out/$a/proto/root_i386 CARGO_TARGET_DIR=$out/$a/cargo-target
        export PKGREPO=$out/$a/packages/repo.redist VERSION="gpu-run012-tl10-$profile-$a"
        mkdir -p "$ROOT" "$out/$a/packages"
        cd "$CODEMGR_WS"
        . ./myenv.sh
        intel=$CODEMGR_WS/usr/src/uts/intel
        for m in drm_core linuxkpi drm_helpers drm_kms; do
            cd "$intel/$m"
            build_module
            test -s "obj64/$m"
        done
        /usr/gnu/bin/nm -g "$intel/linuxkpi/obj64/linuxkpi" > "$out/$a/lkpi.nm"
        /usr/gnu/bin/nm -g "$intel/drm_core/obj64/drm_core" > "$out/$a/drm.nm"
        grep ' T drm_illumos_gem_revoke_mappings$' "$out/$a/drm.nm"
        if [[ $profile == paired ]]; then
            for s in prepare accept cancel; do grep " T lkpi_npe_$s$" "$out/$a/lkpi.nm"; done
            for s in retire_v2 bar_v1 dma_free_checked;do grep " U i_ddi_npe_$s$" "$out/$a/lkpi.nm";done
            for s in unload_v1 map_as_v1;do grep " U i_ddi_npe_$s$" "$out/$a/drm.nm";done
        elif grep 'i_ddi_npe_' "$out/$a/"*.nm; then exit 1;fi
        cd "$intel/i915n"
        for variant in headless display; do
            display=0
            if [[ $variant == display ]]; then display=1; fi
            build_module VARIANT="$variant" DISPLAY="$display"
            expected=158
            if [[ $a == A1 ]]; then expected=165; fi
            [[ $(find "${variant}64/obj" -name '*.o' | wc -l) == $((expected+134*display)) ]]
            /usr/gnu/bin/nm -g "${variant}64/i915n" > "$out/$a/$variant.nm"
            grep ' U drm_illumos_gem_revoke_mappings$' "$out/$a/$variant.nm"
        done
    ) 2>&1 | tee "$out/$a.log"
done
sha256sum --quiet -c inputs.sha256
