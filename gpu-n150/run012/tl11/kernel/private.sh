#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")/usr/src
dir="$src/contrib/linux/drivers/gpu/drm/i915"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
mkdir "$t/linux"
printf 'struct mutex { int held; };\n' >"$t/linux/mutex.h"
sed -n '/^const struct i915n_check3_owner \*$/,/^}/p' "$src/uts/common/io/linuxkpi/src/lkpi_pci.c" >"$t/private.h"
sed -n '/^static bool i915n_private_same(/,/^}/p; /^static int i915n_private_register(/,/^}/p; /^static int i915n_private_prepare(/,/^}/p' "$dir/i915_driver.c" >>"$t/private.h"
sed -n '/^int i915n_check3_reserve(/,/^}/p' "$dir/i915n_check3.inc" >>"$t/private.h"
test "$(grep -c 'ret = i915n_check3_reserve(i915, &c->installed);' "$t/private.h")" = 1
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -I"$dir" -DDRM_ILLUMOS_HAS_GEM_REVOKE_MAPPINGS \
    -fsanitize=undefined -fno-sanitize-recover=all "$here/private.c" -o "$t/check"
"$t/check"
