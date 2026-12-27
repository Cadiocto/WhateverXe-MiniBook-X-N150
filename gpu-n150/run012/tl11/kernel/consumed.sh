#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
dir=$(realpath "$1")/usr/src/contrib/linux/drivers/gpu/drm/i915
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed -n '/^static bool check3_current(/,/^}/p; /^static int check3_bind(/,/^}/p;
    /^static int check3_stop(/,/^}/p; /^static int check3_collect(/,/^}/p;
    /^static int check3_close_file(/,/^}/p; /^int i915n_check3_cancel(/,/^}/p' \
    "$dir/i915n_check3.inc" > "$t/consumed.h"
flags=()
if [[ ${2:-after} == before ]]; then flags=(-DBEFORE); fi
"${CC:-cc}" -std=gnu11 -Wall -Wextra -Werror -O2 -I"$t" -I"$dir" -fsanitize=undefined \
    -fno-sanitize-recover=all "${flags[@]}" "$here/consumed.c" -o "$t/check"
"$t/check"
