#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
k=$1/usr/src/uts
x=$k/intel/tp_iichid
mkdir "$tmp/sys"
cp "$k/common/sys/"vuid_{event,wheel}.h "$tmp/sys/"
printf 'typedef unsigned short ushort_t; typedef unsigned char uchar_t; struct timeval32 { int tv_sec,tv_usec; };\n' > "$tmp/sys/types32.h"
flags=(-std=c99 -D_DEFAULT_SOURCE -include strings.h -g -O1 -Wall -Wextra -Werror -fno-omit-frame-pointer -no-pie -fsanitize=address,undefined -fno-sanitize-recover=all -I"$tmp" -I"$x")
files=("$x"/tp_{hid_layout,hid_field,hmt_core,ihid_wire,iichid_input,pointer_core,vuid_map}.c)
case $2 in
 baseline|gestures)
    if [[ $2 = baseline ]]; then flags+=(-DP40); fi
    cc "${flags[@]}" tests/gestures.c "${files[@]}" -o "$tmp/g"
    "$tmp/g" ;;
 tap)
    cc "${flags[@]}" tests/taps.c "${files[@]}" -o "$tmp/taps"
    shift 2
    "$tmp/taps" "$@" ;;
 streams|xorg)
    python3 tests/stream_test.py "$x" "$2" "${3:-}" >"$tmp/unit.c"
    cc "${flags[@]}" "$tmp/unit.c" "${files[@]}" -o "$tmp/u"
    "$tmp/u" ;;
 *) exit 2;;
esac
