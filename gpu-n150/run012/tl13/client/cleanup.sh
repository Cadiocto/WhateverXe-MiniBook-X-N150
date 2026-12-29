#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Exercise both versions of the client with the same one-shot transport.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
cd "$(dirname "$(realpath "$0")")"/../..
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
base=6e31a5ebe83ff4d4ca06119255c8178c89849f53
bash tl12/client/stage.sh "$work/src" >/dev/null
p="$work/src/tl11/first"
git show "$base:gpu-n150/run012/tl11/first/providers.c" > "$p/before.c"
for src in before providers; do
    flags=()
    if [[ $src == before ]]; then flags=(-DPRIOR_CLEANUP); fi
    gcc -O1 -Wall -Wextra -Werror -fno-omit-frame-pointer -fsanitize=address,undefined \
        -fno-sanitize-recover=all -no-pie -std=gnu11 -I"$p" -Itl06/display/rotate \
        -DCHECK3_QUALIFICATION -DCHECK3_CAPTURE -DCHECK3_FIXTURE -DCHECK3_LINK_IRIS -Dioctl=__wrap_ioctl \
        "${flags[@]}" "$p/first.c" "$p/$src.c" "$p/transport_test.c" \
        -l:libEGL.so.1 -l:libGLESv2.so.2 -ldl -o "$work/check"
    for sample in busy busy-zero busy-io; do
        mkdir -m700 "$work/$src-$sample"
        (cd "$work/$src-$sample" && timeout 10s "$work/check" "$sample")
    done
done
