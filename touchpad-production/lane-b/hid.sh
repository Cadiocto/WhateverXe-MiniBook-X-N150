#!/bin/bash
set -euo pipefail
c=$(dirname "$0")
x=$1/usr/src/uts/intel/tp_iichid
tmp=$(mktemp -d ./hid.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/sys"
cp "$2/usr/src/uts/common/sys/vuid_event.h" "$tmp/sys/"
printf 'typedef unsigned short ushort_t; typedef unsigned char uchar_t; struct timeval32 { int tv_sec,tv_usec; };\n' > "$tmp/sys/types32.h"
set -x
cc -std=c99 -D_DEFAULT_SOURCE -include strings.h -g -O1 -Wall -Wextra -Werror -fno-omit-frame-pointer -no-pie -fsanitize=address,undefined -fno-sanitize-recover=all -I"$tmp" -I"$x" "$c/hid.c" "$x"/tp_{hid_layout,hid_field,hmt_core,ihid_wire,iichid_input,pointer_core,vuid_map}.c -o "$tmp/hid"
"$tmp/hid"
