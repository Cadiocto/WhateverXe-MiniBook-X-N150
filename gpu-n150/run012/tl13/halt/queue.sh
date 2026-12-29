#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
[[ $# == 2 && ( $2 == before || $2 == after ) ]] || exit 2
k=$(realpath "$(dirname "$0")/../../tl11/kernel")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$k/halt.sh" "$tmp"
sed -e '/^static int scenario, owned,/a static void after_pm(void);' \
    -e '/^	rpm = 0;$/a\	after_pm();' \
    -e '/^int main(void)/,$d' "$k/halt.c" > "$tmp/halt.c"
grep -q '^[[:space:]]*after_pm();' "$tmp/halt.c"
if [[ $2 == before ]]; then echo '#define QUEUE_BEFORE' >> "$tmp/halt.c"; fi
cat "$(dirname "$0")/queue.c" >> "$tmp/halt.c"
bash "$tmp/halt.sh" "$1"
