#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
dir=$(realpath "$1")/usr/src/contrib/linux/drivers/gpu/drm/i915
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed -n '/^static bool check3_stop_guard(/,/^}/p; /^static bool check3_ring_stopped(/,/^}/p; /^static bool check3_mia_reset(/,/^}/p;
    /^static bool check3_ct_idle_closed(/,/^}/p; /^static int check3_aux_stop(/,/^}/p;
    /^static bool check3_uc_held(/,/^}/p; /^static bool check3_quiet(/,/^}/p; /^static int check3_halt(/,/^}/p' "$dir/i915n_check3.inc" >"$t/quiesce.h"
sed -n '/^int intel_guc_ct_rpm_check(/,/^}/p' "$dir/gt/uc/intel_guc_ct.c" >"$t/ct.h"
sed -n '/^static inline void intel_uc_fw_sanitize(/,/^}/p' "$dir/gt/uc/intel_uc_fw.h" >>"$t/ct.h"
grep -q 'int stop = i915n_check3_cancel(i915)' "$dir/i915_driver.c"
grep -A6 'if (__intel_engine_stop_cs(engine, 1000,' "$dir/gt/intel_engine_cs.c" | grep -q 'return -ETIMEDOUT;'
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -fsanitize=undefined \
    -fno-sanitize-recover=all "$here/halt.c" -o "$t/check"
"$t/check"
