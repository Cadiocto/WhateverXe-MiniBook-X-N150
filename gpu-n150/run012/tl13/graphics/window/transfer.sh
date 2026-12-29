#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Usage: bash transfer.sh MESA_SOURCE XCB_INCLUDE NEW_DIRECTORY [RUN012]
set -euo pipefail
[[ ( $# == 3 || $# == 4 ) && $(uname -sm) == 'Linux x86_64' ]]
export LC_ALL=C LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export EGL_PLATFORM=surfaceless MESA_SHADER_CACHE_DISABLE=true
unset WAYLAND_DISPLAY DISPLAY MESA_LOADER_DRIVER_OVERRIDE DRI_PRIME INTEL_NO_HW N150_TEST_REFUSE_WAIT N150_TEST_REFUSE_RETURN
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
here=$(dirname "$(realpath "$0")")
root=$(realpath -e "${4:-$here/../../..}")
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
blit=$root/tl13/graphics/blit
gcc -std=gnu11 -O2 -Wall -Wextra -Werror -fno-omit-frame-pointer -fsanitize=address,undefined \
    -no-pie -fno-sanitize-recover=all "${includes[@]}" -I"$xcb" \
    -Icomposition -I"$canvas" -I"$scene" -I"$blit" \
    composition/frame.c display/rotate/rotate.c "$canvas/canvas.c" "$scene"/{scene,oracle}.c \
    "$blit/software.c" "$here"/{transfer,test-transfer}.c \
    -Wl,-z,now,-z,defs -Wl,--wrap=eglCreateSync,--wrap=eglWaitSync,--wrap=eglClientWaitSync,--wrap=eglDestroySync \
    -l:libEGL.so.1 -l:libGLESv2.so.2 -lm -o "$out/check-transfer"
cd "$out"
timeout 90s ./check-transfer | tee transfer.log
rc=0
N150_TEST_REFUSE_WAIT=1 timeout 30s ./check-transfer > refuse.log || rc=$?
[[ $rc == 42 ]] && grep -q '^Rejected EGL wait: .* HOLD\.$' refuse.log || exit 1
tail -1 refuse.log
rc=0
N150_TEST_REFUSE_RETURN=1 timeout 30s ./check-transfer > return.log || rc=$?
[[ $rc == 43 ]] && grep -q '^Rejected EGL return: .* HOLD\.$' return.log || exit 1
tail -1 return.log
