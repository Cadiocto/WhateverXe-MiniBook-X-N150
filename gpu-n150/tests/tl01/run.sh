#!/bin/bash
set -eu
gpu=$(realpath "$(dirname "$0")/../..")
t=$gpu/tests
m=$gpu/run012/tl01
a=$(realpath "$1")/usr/src/uts/intel/io/i915n/illumos
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export ASAN_OPTIONS=detect_leaks=0
flags=(-std=gnu11 -O1 -Wall -Wextra -Werror -Wno-unused-parameter -fno-sanitize-recover=all -ffunction-sections -Wl,--gc-sections -no-pie -fsanitize=address,undefined -I"$t"/fixtures/adln-lkpi -I"$t"/fixtures -I"$m" -I"$a")
gcc "${flags[@]}" "$a"/adln_*.c "$m"/scanout.c "$m"/bo.c "$t"/tl01/scan.c -o "$tmp"/scan
"$tmp"/scan
python3 -I -B "$t"/tl01/encoders.py "$1" >"$tmp"/encoders.h
gcc "${flags[@]}" -I"$tmp" "$m"/bo.c "$t"/tl01/bo.c -o "$tmp"/bo
"$tmp"/bo
gcc "${flags[@]}" -I"$tmp" "$m"/bo.c "$t"/tl01/scratch.c -o "$tmp"/scratch
"$tmp"/scratch
gcc "${flags[@]}" -I"$tmp" "$a"/adln_*.c "$m"/scanout.c "$m"/bo.c "$t"/tl01/chain.c -o "$tmp"/chain
"$tmp"/chain
