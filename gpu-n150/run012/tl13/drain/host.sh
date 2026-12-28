#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0
d=$(dirname "$(realpath "$0")")
gate=$(realpath "$1")
u=$(realpath "$2")/usr/src/uts
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
mkdir generated
cp -R "$gate" before
(cd before && git apply --no-index --whitespace=error-all -R "$d/gate.diff")
python3 -IB "$d/test.py" before before
python3 -IB "$d/test.py" "$gate" after
overlay=$gate/usr/src/uts
source <(sed -n '/^f=(-Werror/,/^   .*gfx_private")/p; /^f+=(/,/^   -DNPE_VGATEXT_OWNER)/p' "$d/../../tl11/iommu/console.sh")
test "${f[-1]}" == -DNPE_VGATEXT_OWNER
f+=(-I"$overlay/../common")
src=$overlay/i86pc/io/immu_dvma.c
gcc "${f[@]}" -c "$src" -o immu.o
nm -a immu.o | grep -E ' (i_ddi_npe_retire_v2|immu_witness_match|immu_cold_witness)$'
sha256sum immu.o
if [[ -n ${SMATCH:-} ]]; then
    for stage in before after; do
        tree=$overlay
        if [[ $stage == before ]]; then tree=$t/before/usr/src/uts; fi
        gcc "${f[@]}" -E -P "$tree/i86pc/io/immu_dvma.c" -o immu.c
        "$SMATCH" --project=illumos_kernel --fatal-checks -m64 -D__illumos__ -D__sun -D_KERNEL immu.c >"$stage.log" 2>&1 || test -s "$stage.log"
        sed -E 's|^.*immu.c:[0-9]+ ||; s/ [(]see line [0-9]+[)]$//' "$stage.log" >"$stage.list"
        echo "$stage"
        cat "$stage.list"
    done
    grep -v '^immu_payload_tree() ' before.list >expected
    test "$(grep -c '^immu_payload_tree() ' before.list)" -eq 2
    cmp expected after.list
    echo 'Two private path diagnostics resolved. All remaining diagnostics identical.'
fi
