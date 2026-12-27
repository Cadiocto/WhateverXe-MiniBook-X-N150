#!/bin/bash
# Linux only. Usage: BASE-TL09 TL10-export NEW_OUTPUT INPUT_DIRECTORY [full]
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 PYTHONDONTWRITEBYTECODE=1
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
base=$(realpath "$2")
out=$(realpath -m "$3")
inp=$(realpath "$4")
mkdir "$out"
check=$out/view
mkdir "$check"
for name in inputs dev repo; do ln -s "$root/$name" "$check/$name"; done
python3 -IB "$v/stage.py" "$base" "$check/work"
old="$v/../tl09/check.sh"
ten="$v/../tl10"
bash "$v/retire/check.sh" "$root" "$base" "$check/work"
bash "$ten/gt/check.sh" "$root" "$check/work"
# Preserve the previous suites. Select the new exact PCI source pin.
test "$(grep -c 'v/platform/fma.sh' "$old")" = 1
test "$(grep -cF 'v/../tl08/stop/check.sh' "$old")" = 1
bash -c "$(sed 's@v/platform/fma.sh@v/../tl11/owner/fma.sh@;s@v/../tl08/stop/check.sh@v/../tl11/owner/stop.sh@' "$old")" "$old" \
    "$check" "$out/tests" "$inp/headers.tar.xz" "${5:-}"
bash "$ten/platform/check.sh" "$check" "$out/tests/gate"
bash "$v/post-owner.sh" "$v/../../.." "$out" "$out/post"
bash "$v/owner/check.sh" "$v/../../.." "$out" "$out/payload"
bash "$v/iommu/check.sh" "$out" "$out/isolation"
bash "$ten/gem/check.sh" "$check/work" "$out/tests/gate/retire" "$inp/c893" "$root/inputs/tools/rest/work/r/work/r/work/restored/run/TL01/tools/gate" "$out/gem"
for a in A0 A1; do
    bash "$v/first/followup/check.sh" "$check/work/$a"
    bash "$v/kernel/irq-work.sh" "$check/work/$a"
    bash "$v/kernel/scheduler.sh" "$root" "$check/work/$a"
    bash "$v/kernel/consumed.sh" "$check/work/$a"
    bash "$v/kernel/cancel.sh" "$check/work/$a"
    bash "$v/kernel/halt.sh" "$check/work/$a"
    bash "$v/kernel/poststop.sh" "$check/work/$a"
    bash "$v/kernel/teardown.sh" "$check/work/$a"
    bash "$v/kernel/private.sh" "$check/work/$a"
    bash "$v/kernel/words.sh" "$check/work/$a"
done
bash "$v/first/check.sh" "$out/check3" "$check/work"
bash "$v/first/gate.sh" "$out/check3" "$out/tests/gate"
python3 -IB "$v/ci/host_providers.py" "$out/tests"
if [[ ${5:-} == full ]]; then
    bash "$v/desktop/check.sh" "$check" "$out/desktop"
fi
echo 'TL11 Linux-only tests complete. HOLD.'
