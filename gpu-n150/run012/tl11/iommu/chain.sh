#!/bin/bash
# Linux-only joined RAM execution. Arguments: TL11 integration, its isolation
# test directory, console.sh output, NEW directory.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
v=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
gate=$(realpath "$2")
console=$(realpath "$3")
out=$(realpath -m "$4")
mkdir "$out"
cp "$v/end-remove.h" "$v/../../../tests/fixtures/adln-npe-properties.h" "$out/"
python3 -IB "$v/chain.py" "$gate" "$console" "$out"
# One spy for boot config and one for the subsequent LinuxKPI writes.
sed 's/pci_config_put16/boot_config_put16/g' "$gate/pcie.c" > "$out/pcie.c"
echo 'kthread_t *host_current(void) { return threadp(); }' >> "$out/test.c"
p="$v/../../tl10/platform"
# All three units use the same RAM thread in place of kernel %gs.
printf '%s\n' '#undef curthread' 'extern kthread_t *host_current(void);' \
    '#define curthread host_current()' '#define TL13_JOINED_BARS 1' > "$out/peer.c"
sed '/^int advance(/,$d' "$p/recipient.c" >> "$out/peer.c"
cat "$v/active.c" "$v/end-remove.h" "$v/probe.c" >> "$out/peer.c"
# For each tree run its own cancellation code inside the mock remove.
for a in A0 A1; do
    src="$root/view/work/$a/usr/src/contrib/linux/drivers/gpu/drm/i915"
    mkdir "$out/$a"
    sed -n '/^static int check3_close_file(/,/^}/p; /^int i915n_check3_cancel(/,/^}/p' \
        "$src/i915n_check3.inc" > "$out/$a/cancel.h"
    sed -n '/^bool i915n_release_blocked(/,/^}/p' "$src/i915_driver.c" > "$out/$a/end-stop.h"
    sed -n '/^static int check3_begin(/,/^}/p; /^static int check3_stop(/,/^}/p; /^static int check3_collect(/,/^}/p' \
        "$src/i915n_check3.inc" >> "$out/$a/end-stop.h"
    sed -n '/^static void i915n_snapshot_stop(/,/^}/p' "$src/i915_driver.c" >> "$out/$a/end-stop.h"
    cp "$v/../../tl12/stop/receipt.h" "$v/../../tl12/stop/receive.h" "$out/$a/"
    cp "$v/end-remove.c" "$v/end-remove.h" "$out/$a/"
    cp "$src/check3_session.h" "$src/check3_abi.h" "$v/no-begin.c" "$out/$a/"
done
# Reuse the pinned two-variant LinuxKPI compile and sanitizer settings.
test "$(grep -cF '"$out/test.c" "$out/bar.o"' "$p/link.sh")" = 1
bash -c "$(sed 's|"$out/test.c" "$out/bar.o"|"$out/test.c" "$out/video.c" "$out/pcie.c" "$out/$a/no-begin.c" "$out/$a/end-remove.c" "$out/bar.o"|' "$p/link.sh")" \
    "$p/link.sh" "$root/view" "$out" "$out/peer.c"
