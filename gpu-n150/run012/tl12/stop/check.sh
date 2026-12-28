#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
s=$(dirname "$(realpath "$0")")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
export ASAN_OPTIONS=${ASAN_OPTIONS:-detect_leaks=0} UBSAN_OPTIONS=halt_on_error=1
gcc -std=gnu11 -I"$s/../../tl11/first" -Wall -Wextra -Werror -O1 -g \
    -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie -pthread \
    "$s/matrix.c" -o "$t/receipt"
"$t/receipt"
