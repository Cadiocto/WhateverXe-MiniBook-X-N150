#!/bin/bash
# Linux only. Usage: bash check.sh BASE NEW_OUT HEADERS_TAR [full]
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
export PYTHONDONTWRITEBYTECODE=1
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath -m "$2")
headers=$(realpath "$3")
tool=$root/inputs/tools
h=$tool/rest/work/r/work/r/work/restored/run/TL01/tools/gate
mkdir "$out"
python3 -IB "$v/gem/test.py" "$root"
bash "$v/active/check.sh" "$root"
bash "$v/coherent/check.sh" "$root/work" "$h"
bash "$v/platform/fma.sh" "$root/work" "$h"
bash "$v/../tl07/gate/check.sh" "$tool" "$root/work" "$out/gate"
python3 -IB "$v/platform/sid.py" "$out/gate" after
python3 -IB "$v/platform/sid.py" "$out/gate" after dmar
bash "$v/gem/unload.sh" "$out/gate/retire" "$(dirname "$headers")/c893" "$h"
python3 -IB "$v/gem/paired.py" "$root/work" "$out/gate/retire"
bash "$v/platform/offer.sh" "$root" "$out/gate"
for a in A0 A1;do
    nm -g "$out/gate/$a-combined.o" >"$out/$a.nm"
    grep ' T i_ddi_npe_bar_v1$' "$out/$a.nm"
    ld -r -o "$out/$a-driver.o" "$out/gate/$a-combined.o" "$out/gate/retire/driver.o"
    nm -g "$out/$a-driver.o" >"$out/$a-driver.nm"
    for f in i_ddi_npe_bar_v1 i_ddi_npe_detach_held i_ddi_npe_retire_pin_locked i_ddi_npe_dma_free_checked i_ddi_npe_retire_v2 immu_retire_batch immu_retire_confirm;do
        [[ $(grep -c " T $f$" "$out/$a-driver.nm") == 1 ]]
    done
    nm -u "$(find "$out/gate/$a" -name lkpi_pci.o)" | grep ' U i_ddi_npe_bar_v1$'
done
bash "$v/../tl08/stop/check.sh" "$root/work" "$h" "$out/gate" | tee "$out/stop.log"
[[ $(grep -c '17 scenarios passed' "$out/stop.log") == 2 ]]
[[ $(grep -c 'No private nexus' "$out/stop.log") == 2 ]]
if [[ ${4:-} == full ]]; then
    for p in default npe immu paired;do
        bash "$v/../tl07/gate/compile.sh" "$tool/t5" "$tool/rest/work" "$root/work" "$out/prof-$p" "$p"
        [[ $(find "$out/prof-$p" -name '*.o'|wc -l) == 14 ]]
        if nm -g "$out/prof-$p/immu_dvma.o" |grep -E 'i_ddi_npe_(bar_v1|retire_v2)$';then exit 1;fi
    done
    bash "$v/graphics/check.sh" "$root" "$out/graphics"
    mkdir "$out/render"
    python3 -IB "$tool/../render/tests/check.py" "$out/graphics/candidate" "$root/work/A1" "$out/render"
    for code in "$root/repo" "$out/graphics/candidate";do
        python3 -IB "$v/graphics/buffers.py" "$root" "$code" "$out/render"
    done
    python3 -IB "$v/desktop/check.py" "$root/repo" "$out/front"
    mkdir "$out/front/headers"
    tar -xJf "$headers" -C "$out/front/headers"
    python3 -IB "$v/desktop/x11.py" "$root/repo" "$out/front" "$out/front/headers/usr/include"
    (cd "$root/repo/gpu-n150/run011" && python3 -B -m unittest -v test_client test_input11 test_hid11 test_desk_trial11)
fi
echo 'PASS TL09 Linux host only'
