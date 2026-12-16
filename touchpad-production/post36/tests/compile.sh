#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
k=$1/usr/src/uts
x=$k/intel/tp_iichid
mkdir "$tmp/sys"
cp "$k/common/sys/vuid_event.h" "$tmp/sys/"
printf 'typedef unsigned short ushort_t; typedef unsigned char uchar_t; struct timeval32 { int tv_sec,tv_usec; };\n' > "$tmp/sys/types32.h"
flags=(-std=c99 -D_DEFAULT_SOURCE -include strings.h -g -O1 -Wall -Wextra -Werror -fno-omit-frame-pointer -no-pie -fsanitize=address,undefined -fno-sanitize-recover=all -I"$tmp" -I"$x")
case $2 in
 baseline|click)
 if [ "$2" = baseline ]; then flags+=(-DBASELINE); fi
 cc "${flags[@]}" tests/click.c "$x"/tp_{hid_layout,hid_field,hmt_core,ihid_wire,iichid_input,pointer_core,vuid_map}.c -o "$tmp/t"
 if [ "$2" = baseline ]; then
    rc=0; "$tmp/t" > "$tmp/out" || rc=$?
    cat "$tmp/out"; test "$rc" = 33; grep -Fxq 'REJECT wrong physical side' "$tmp/out"
    python3 tests/extract.py "$x" legacy > "$tmp/negative.c"
    cc "${flags[@]}" "$tmp/negative.c" -o "$tmp/negative"
    "$tmp/negative"
 else
    "$tmp/t"
    shift 2
    for f in "$@"; do "$tmp/t" "$f"; done
 fi;;
 streams)
 python3 tests/extract.py "$x" > "$tmp/streams.c"
 cc "${flags[@]}" "$tmp/streams.c" "$x"/tp_vuid_map.c -o "$tmp/t"
 "$tmp/t";;
 *) exit 2;;
esac
