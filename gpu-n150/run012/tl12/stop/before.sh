#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Usage: bash before.sh INTEGRATION CONSOLE NEW_OUTPUT on build 7 inputs.
set -euo pipefail
root=$(git rev-parse --show-toplevel)
base=51811de77af694fed7e62904f6aafc65c64b679e
out=$(realpath -m "$3")
mkdir "$out"
git -C "$root" archive "$base" gpu-n150/run012/{tl10/platform,tl11/iommu} | tar -xf - -C "$out"
io="$out/gpu-n150/run012/tl11/iommu"
for a in A0 A1; do
    test "$(git hash-object "$1/view/work/$a/usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c")" = 3b1261f936e97d7205b58382307b09d43dbe10bc
done
# Only the observer changes. The dispatcher, remove and shutdown are real.
cat >> "$io/end-remove.c" <<'C'
#include <stdio.h>
void baseline_receipt(void)
{
    struct n150_check3_frame m = end;
    struct i915n_check3 *c = &gpu.i915n.check3;
    int err = dispatch(c, &m);
    assert(c->session.last.stop.flags == N150_C3_STOP_OK && !c->file);
    assert(err == -EPERM && !m.stop.flags && revokes == 1 && halts == 1);
    puts("FAIL client receipt: END EBUSY, reserved cancel STOP_OK, remove complete, END EPERM, no delivery");
    fflush(stdout);
}
C
sed -i '/CHECK_ACTIVE(command==2 && !pci_get_drvdata(d));/a\            { extern void baseline_receipt(void); baseline_receipt(); }' "$io/probe.c"
bash "$io/chain.sh" "$1" "$1/isolation" "$2" "$out/run" | tee "$out/log"
test "$(grep -c '^FAIL client receipt:' "$out/log")" -eq 2
test "$(grep -c '^PASS RAM CHECK-3 END' "$out/log")" -eq 2
echo 'Expected regression reproduced on A0 and A1. No GPU execution.'
