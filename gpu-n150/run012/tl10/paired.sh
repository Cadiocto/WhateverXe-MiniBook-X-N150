#!/bin/bash
# Linux only. Additional complete C matrix using the candidate Gate headers.
set -euo pipefail
view=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
t=$view/inputs/tools
h=$t/rest/work/r/work/r/work/restored/run/TL01/tools/gate
for a in A0 A1; do
    python3 -IB - "$t/rest/input/checks/remap-objects.py" "$view/work/$a" "$h" "$out/$a" <<'PY'
import sys,pathlib
sys.argv=sys.argv[1:]
p=pathlib.Path(sys.argv[0])
s=p.read_text()
needle='"${base[@]}" -MD'
assert s.count(needle)==1 and s.count('linuxkpi*) more=(')==1
s=s.replace(needle, '''"${base[@]}" -DNPE_PCI_LIFETIME_AUDIT -DIMMU_PCI_CONTEXT_AUDIT -DIMMU_NPE_RETIRE -I"$repo/../gate/usr/src/uts/common" -I"$repo/../gate/usr/src/uts/i86pc" -MD''')
s=s.replace('linuxkpi*) more=(', 'linuxkpi*) more=(-DLKPI_NPE_CHECKED_FREE -DLKPI_NPE_RETIRE ')
exec(compile(s,p,'exec'))
PY
    find "$out/$a/linuxkpi" -name '*.o' | LC_ALL=C sort | xargs ld -r -o "$out/$a/linuxkpi.host.o"
    nm -g "$out/$a/linuxkpi.host.o" > "$out/$a/native-pair.nm"
    for sym in lkpi_npe_prepare lkpi_npe_accept lkpi_npe_cancel; do
        grep " T $sym$" "$out/$a/native-pair.nm"
    done
    for sym in i_ddi_npe_bar_v1 i_ddi_npe_retire_v2 i_ddi_npe_dma_free_checked; do
        grep " U $sym$" "$out/$a/native-pair.nm"
    done
    for m in headless display; do
        find "$out/$a/$m" -name '*.o' | LC_ALL=C sort | xargs ld -r -o "$out/$a/$m.host.o"
        nm -u "$out/$a/$m.host.o" >"$out/$a/$m.imports"
        grep ' U drm_illumos_gem_revoke_mappings$' "$out/$a/$m.imports"
    done
done
