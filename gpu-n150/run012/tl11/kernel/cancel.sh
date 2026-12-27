#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
dir=$(realpath "$1")/usr/src/contrib/linux/drivers/gpu/drm/i915
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed -n '/^static int check3_close_file(/,/^}/p; /^int i915n_check3_cancel(/,/^}/p' "$dir/i915n_check3.inc" >"$t/cancel.h"
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -I"$dir" -fsanitize=undefined \
    -fno-sanitize-recover=all "$here/cancel.c" -o "$t/check"
"$t/check"
