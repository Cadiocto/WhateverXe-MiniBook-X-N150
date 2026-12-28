#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
p=$(realpath "${1:-$d/../../tl12}")
cd "$d"
sed -n '/^+lkpi_npe_receipt_v1(/,/^+}/p' "$p/stop/route.diff" | sed 's/^+//' > "$t/route.inc"
sed -n '/^+struct drm_file;/,/^+#endif/p' "$p/owner/owner.diff" | sed '/^+#endif/d;s/^+//' > "$t/owner.inc"
test "$(grep -c '^vgatext_npe_check3(' "$t/owner.inc")" = 1
test "$(grep -c '^lkpi_npe_receipt_v1(' "$t/route.inc")" = 1
gcc -O1 -Werror -Wall -Wextra -pthread -std=gnu11 -I"$t" -I"$p/stop" -I../../tl11/first -fno-optimize-sibling-calls -fno-omit-frame-pointer -fsanitize=address,undefined -no-pie "${@:2}" watch.c -o "$t/watch"
timeout 15s "$t/watch"
