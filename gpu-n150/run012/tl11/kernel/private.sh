#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
dir=$(realpath "$1")/usr/src/contrib/linux/drivers/gpu/drm/i915
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed -n '/^static int i915n_private_register(/,/^}/p; /^static int i915n_private_prepare(/,/^}/p' "$dir/i915_driver.c" >"$t/private.h"
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -DDRM_ILLUMOS_HAS_GEM_REVOKE_MAPPINGS \
    -fsanitize=undefined -fno-sanitize-recover=all "$here/private.c" -o "$t/check"
"$t/check"
