#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
dir=$(realpath "$1")/usr/src/contrib/linux/drivers/gpu/drm/i915
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed -n '/^bool i915n_ggtt_flush_stopped(/,/^}/p' "$dir/gt/intel_tlb.c" >"$t/teardown.h"
sed -n '/^static bool i915n_mask_hwsp(/,/^}/p; /^static void i915n_set_pte(/,/^}/p; /^int i915n_ggtt_restore(/,/^}/p; /^static void gen8_ggtt_insert_entries(/,/^}/p' "$dir/gt/intel_ggtt.c" >>"$t/teardown.h"
sed -n '/^static bool check3_parked(/,/^}/p; /^static int check3_park(/,/^}/p; /^static bool check3_forcewake_idle(/,/^}/p' "$dir/i915n_check3.inc" >>"$t/teardown.h"
sed -n '/^static void cleanup_status_page(/,/^}/p' "$dir/gt/intel_engine_cs.c" >>"$t/teardown.h"
sed -n '/^int i915n_uncore_dispose(/,/^}/p' "$dir/intel_uncore.c" >>"$t/teardown.h"
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -fsanitize=undefined \
    -fno-sanitize-recover=all "$here/teardown.c" -o "$t/check"
"$t/check"
sed -n '/^static int i915n_unbind_final(/,/^}/p' "$dir/i915_vma.c" >"$t/terminal.h"
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -fsanitize=undefined \
    -fno-sanitize-recover=all "$here/terminal.c" -o "$t/final"
"$t/final"
