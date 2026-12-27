#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Usage: build.sh TL11_PATCHED_TL06 FRESH_OUT [LINUX_HEADER_CHECKOUT [MESA XCB_INCLUDE]]
set -euo pipefail
[[ $# == 2 || $# == 3 || $# == 5 ]]
m=$(cd "$(dirname "$0")" && pwd)
tl=$(cd "$1" && pwd)
mkdir "$2"
out=$(cd "$2" && pwd)
cc=${CC:-gcc}
flags=(-std=gnu11 -O2 -Wall -Wextra -Werror -fPIC -I"$tl/composition")
if [[ $# -ge 3 ]]; then
    [[ $(uname -s) == Linux && $(uname -m) == x86_64 ]]
    h=$(cd "$3" && pwd)
    flags+=(-I"$h/ffmpeg" -I"$h/va" -I"$h/libdrm" -I"$h/libdrm/include/drm")
    if [[ $# == 5 ]]; then
        mesa=$(cd "$4" && pwd)
        xcb=$(cd "$5" && pwd)
        [[ -f $mesa/include/GLES3/gl31.h && -f $mesa/src/gbm/main/gbm.h && -f $xcb/xcb/present.h ]]
        flags+=(-I"$mesa/include" -I"$mesa/src/gbm/main" -I"$xcb")
    else
        flags+=(-DN150_HOST_ADAPTER)
    fi
    libs=(-l:libavformat.so.61 -l:libavcodec.so.61 -l:libavutil.so.59 -l:libva-drm.so.2
        -l:libva.so.2 -l:libdrm.so.2 -l:libGLESv2.so.2 -l:libEGL.so.1 -l:libgbm.so.1
        -l:libxcb.so.1 -l:libxcb-dri3.so.0 -l:libxcb-present.so.0)
else
    packages=(libavformat libavcodec libavutil libva-drm libva libdrm egl glesv2 gbm xcb-dri3 xcb-present xcb)
    pkg-config --atleast-version=1.22 libva
    pkg-config --atleast-version=61 libavcodec
    read -ra includes <<<"$(pkg-config --cflags "${packages[@]}")"
    flags+=("${includes[@]}")
    read -ra libs <<<"$(pkg-config --libs "${packages[@]}")"
fi
src=("$m/decode.c" "$m/process.c" "$m/colors.c" "$m/present.c"
     "$tl/composition/frame.c" "$tl/composition/x11.c" "$tl/display/rotate/rotate.c")
"$cc" "${flags[@]}" -shared "${src[@]}" -Wl,-z,now,-z,defs "${libs[@]}" -o "$out/libn150video.so"
"$cc" "${flags[@]}" -DN150_MEDIA_TEST "${src[@]}" -Wl,-z,now,-z,defs "${libs[@]}" -o "$out/probe"
"$cc" "${flags[@]}" "$m/test.c" -L"$out" -Wl,-z,now,-z,defs -ln150video "${libs[@]}" -o "$out/check"
LD_LIBRARY_PATH="$out${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" "$out/check"
"$cc" "${flags[@]}" "$m/timing.c" -L"$out" -Wl,-z,now,-z,defs -ln150video "${libs[@]}" -o "$out/timing"
LD_LIBRARY_PATH="$out${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" "$out/timing"
"$out/probe" --test-metadata
"$cc" "${flags[@]}" "$m/vpp-state.c" "$m/process.c" "$m/colors.c" -Wl,-z,now,-z,defs "${libs[@]}" -o "$out/vpp-state"
"$out/vpp-state" 2>"$out/vpp-failures.log" || { cat "$out/vpp-failures.log" >&2; exit 1; }
"$cc" "${flags[@]}" "$m/avsync.c" -Wl,-z,now,-z,defs "${libs[@]}" -o "$out/avsync"
"$out/avsync"
