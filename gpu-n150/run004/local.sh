#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -f "$tmp/t"; rmdir "$tmp"' EXIT
for opt in "-O2" "-O1 -fsanitize=undefined -fno-sanitize-recover=all"; do
 gcc --version|head -1
 echo "$opt"
 gcc -std=c11 -m64 -Wall -Wextra -Werror -pedantic $opt candidate.c test_candidate.c -o "$tmp/t"
 "$tmp/t"
done
