#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
s=$(dirname "$(realpath "$0")")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
base=51811de77af694fed7e62904f6aafc65c64b679e
for f in check3_session.h check3_abi.h; do
    git show "$base:gpu-n150/run012/tl11/first/$f" > "$t/$f"
    cmp "$t/$f" "$s/../../tl11/first/$f"
done
for profile in PRIOR TL12; do
    echo "$profile"
    gcc -std=gnu11 -Wall -Wextra -Werror -O1 -g -D"$profile" -I"$t" \
        -fsanitize=undefined -fno-sanitize-recover=all "$s/compare.c" -o "$t/check"
    "$t/check"
done
