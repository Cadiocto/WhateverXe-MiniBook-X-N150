#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")/usr/src
dir="$src/contrib/linux/drivers/gpu/drm/i915"
kpi="$src/uts/common/io/linuxkpi/src"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed -n '/^#define[[:space:]]*LKPI_NR_IRQS/,/^static volatile uint_t lkpi_irq_nstuck;/p' "$kpi/lkpi_irq.c" >"$t/vector.h"
awk '/^(lkpi_irq_(get|put|thread_stop|hw_disable|wait_idle|free_li|release)|free_irq|pci_free_irq_vectors|pci_irq_vector|drm_dev_unplug)\(/ {print prev; show=1}
    show {print} /^}/ {show=0} {prev=$0}' "$kpi/lkpi_irq.c" "$kpi/lkpi_drm.c" >"$t/release.h"
awk '/^lkpi_npe_(removing|cutoff|unbinding|quiesce)\(/ {print prev; show=1}
    show {print} /^}/ {show=0} {prev=$0}' "$kpi/lkpi_pci.c" >"$t/owner.h"
sed -n '/^void i915n_memory_fault(/,/^}/p; /^bool i915n_release_blocked(/,/^}/p' "$dir/i915_driver.c" >"$t/path.h"
sed -n '/^static int check3_stop(/,/^}/p' "$dir/i915n_check3.inc" >>"$t/path.h"
echo 'static const struct n150_check3_ops check3_ops = { .stop = check3_stop };' >>"$t/path.h"
sed -n '/^static int check3_collect(/,/^}/p; /^static int check3_close_file(/,/^}/p; /^int i915n_check3_cancel(/,/^}/p' "$dir/i915n_check3.inc" >>"$t/path.h"
sed -n '/^static bool i915n_unbinding(/,/^}/p; /^static int i915n_unbind_irq(/,/^}/p;
    /^bool i915n_terminal(/,/^}/p; /^static bool i915n_terminal_owner(/,/^}/p; /^static int i915n_private_release(/,/^}/p;
    /^static int i915n_check3_unbind(/,/^}/p; /^static void i915n_snapshot_stop(/,/^}/p; /^void i915_driver_remove(/,/^}/p' "$dir/i915_driver.c" >>"$t/path.h"
sed -n '/^static void i915_pci_remove(/,/^}/p' "$dir/i915_pci.c" >>"$t/path.h"
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -I"$dir" -fsanitize=undefined \
    -fno-sanitize-recover=all "$here/poststop.c" -o "$t/check"
"$t/check"
