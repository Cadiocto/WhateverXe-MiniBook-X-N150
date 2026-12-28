#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
[[ $# == 2 && ( $2 == before || $2 == after ) ]] || exit 2
here=$(dirname "$(realpath "$0")")
kernel=$(realpath "$here/../../tl11/kernel")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Reuse the production function extraction and controlled external calls of
# halt.sh. Add only observation points. No edits to the driver under test.
cp "$kernel/halt.sh" "$tmp"
sed -e '/^static int scenario, owned,/a static void late(unsigned int);' \
    -e '/^	rpm = 0;$/a\	late(1);' \
    -e '/^	assert(d == \&gpu \&\& forced \&\& rpm \&\& writes == 3);$/a\	late(2);' \
    -e '/^	int ret = actual_ct_check(ct, commit);$/a\	late(4);' \
    -e '/^int main(void)/,$d' "$kernel/halt.c" > "$tmp/halt.c"
[[ $(grep -c '^[[:space:]]*late([124]);$' "$tmp/halt.c") == 3 ]]
if [[ $2 == before ]]; then echo '#define BEFORE 1' >> "$tmp/halt.c"; fi
cat "$here/late.c" >> "$tmp/halt.c"
bash "$tmp/halt.sh" "$1"
