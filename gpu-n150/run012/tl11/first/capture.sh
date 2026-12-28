#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Host only. Pass the TL11 source prepared by first/check.sh and a NEW path.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
cp "$src/first.c" "$out/"
patch -d "$out" --batch --fuzz=0 -p1 < "$here/capture.diff"
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O2 -DCHECK3_QUALIFICATION -DCHECK3_CAPTURE
    -I"$src" -I"$here" -I"$here/../../tl06/display/rotate")
gl=(-l:libEGL.so.1 -l:libGLESv2.so.2 -ldl)
"${cc[@]}" -fPIC -shared -Wl,-z,defs "$out/first.c" "$here/providers.c" \
    "${gl[@]}" -o "$out/qualification-capture.so"
nm -D "$out/qualification-capture.so" > "$out/symbols"
test "$(grep -c ' T first_capture_save$' "$out/symbols")" = 1
if grep -E '(__wrap_|first_capture_(finish|readback)| U first_|save_fixture|capture_data)' "$out/symbols"; then exit 1; fi
"${cc[@]}" "$here/no_context.c" "$out/qualification-capture.so" -o "$out/deny"
"$out/deny"
"${cc[@]}" -DCHECK3_FIXTURE -DCHECK3_LINK_IRIS -Wl,--wrap=ioctl \
    -fsanitize=undefined -fno-sanitize-recover=all "$out/first.c" \
    "$here/providers.c" "$here/transport_test.c" "${gl[@]}" -o "$out/fixture"
python3 -IB "$here/test_capture.py" "$out/fixture"
