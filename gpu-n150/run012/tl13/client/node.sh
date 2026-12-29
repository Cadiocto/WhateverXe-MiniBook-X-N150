#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux only. Test the returned device against an actual /dev/null duplicate.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
cd "$(dirname "$(realpath "$0")")"/../..
root=$PWD
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
base=2fcff04e5fe64ebb7a2d4c94b5f993577e7c2160
for mode in prior after; do
    bash tl12/client/stage.sh "$out/$mode" >/dev/null
    p="$out/$mode/tl11/first"
    flags=()
    if [[ $mode == prior ]]; then
        git show "$base:gpu-n150/run012/tl11/first/providers.c" > "$p/providers.c"
        flags=(-DPRIOR_NODE)
    fi
    gcc -O1 -Wall -Wextra -Werror -fno-omit-frame-pointer -fsanitize=address,undefined \
        -fno-sanitize-recover=all -no-pie -std=gnu11 -I"$p" -I"$root/tl06/display/rotate" \
        -DCHECK3_QUALIFICATION -DCHECK3_CAPTURE -DCHECK3_FIXTURE -DCHECK3_LINK_IRIS \
        -Dioctl=__wrap_ioctl "${flags[@]}" "$p"/{first.c,providers.c,transport_test.c} \
        -l:libEGL.so.1 -l:libGLESv2.so.2 -ldl -o "$out/check"
    for t in bad-node fork-node; do timeout 10s "$out/check" "$t"; done
done
