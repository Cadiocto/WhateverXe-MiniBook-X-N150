#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Isolated Xvfb. Pass /usr/include twice with distro development packages.
set -euo pipefail
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' ]]
export LC_ALL=C LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export EGL_PLATFORM=surfaceless MESA_SHADER_CACHE_DISABLE=true
unset WAYLAND_DISPLAY DISPLAY XAUTHORITY N150_PRIVATE_XVFB MESA_LOADER_DRIVER_OVERRIDE DRI_PRIME INTEL_NO_HW
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
here=$(dirname "$(realpath "$0")")
root=$(realpath "$here/../../..")
mesa=$(realpath -e "$1")
xcb=$(realpath -e "$2")
out=$(realpath -m "$3")
if [[ -f $mesa/GLES3/gl31.h && -f $mesa/gbm.h ]]; then
    includes=(-I"$mesa")
else
    includes=(-I"$mesa/include" -I"$mesa/src/gbm/main")
fi
bash "$root/tl13/session/stage.sh" "$out"
cd "$out/gpu-n150/run012/tl06"
canvas=$root/tl11/desktop2
scene=$root/tl11/render
gcc -std=gnu11 -O2 -Wall -Wextra -Werror -fno-omit-frame-pointer -fsanitize=address,undefined \
    -no-pie -fno-sanitize-recover=all "${includes[@]}" -I"$xcb" \
    -Icomposition -I"$canvas" -I"$scene" -I"$here/../blit" \
    composition/frame.c composition/x11.c display/rotate/rotate.c \
    "$canvas/canvas.c" "$scene/scene.c" "$here/../blit/software.c" "$here"/{window,xvfb}.c \
    -Wl,-z,now,-z,defs -l:libEGL.so.1 -l:libGLESv2.so.2 -l:libgbm.so.1 \
    -l:libxcb.so.1 -l:libxcb-present.so.0 -l:libxcb-dri3.so.0 -lm -o "$out/check-xvfb"
cd "$out"
timeout 90s ./check-xvfb | tee offline.log
if ! xvfb-run -a -e "$out/server.log" -s '-screen 0 1200x1920x24 -nolisten tcp -extension GLX -nocursor' \
    env N150_PRIVATE_XVFB=1 timeout 90s ./check-xvfb | tee xvfb.log; then
    tail -n 12 server.log >&2
    exit 1
fi
grep -q '^Xvfb PASS ' xvfb.log
