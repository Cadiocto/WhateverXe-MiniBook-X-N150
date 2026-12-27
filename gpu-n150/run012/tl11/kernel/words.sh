#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
inc=$(realpath "$1")/usr/src/contrib/linux/drivers/gpu/drm/i915/i915n_check3.inc
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed -n '/^static int check3_payload(/,/^static const struct n150_check3_ops check3_ops/{ /^static const struct n150_check3_ops check3_ops/!p; }' "$inc" > "$t/words.h"
test "$(grep -c '^static int ' "$t/words.h")" = 3
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -fsanitize=undefined \
    -fno-sanitize-recover=all "$here/words.c" -o "$t/check"
"$t/check"
