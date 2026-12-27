#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux only. Native headers, software renderer, no display or render node.
set -euo pipefail
[[ $# == 4 || $# == 5 ]]
[[ $(uname -sm) == 'Linux x86_64' ]]
export LC_ALL=C LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export EGL_PLATFORM=surfaceless MESA_SHADER_CACHE_DISABLE=true
unset WAYLAND_DISPLAY DISPLAY MESA_LOADER_DRIVER_OVERRIDE DRI_PRIME INTEL_NO_HW
here=$(dirname "$(realpath "$0")")
tl=$(realpath "$1/gpu-n150/run012/tl06")
mesa=$(realpath "$2")
xcb=$(realpath "$3")
out=$(realpath -m "$4")
[[ -f $mesa/include/GLES3/gl31.h && -f $mesa/src/gbm/main/gbm.h && -f $xcb/xcb/present.h ]]
if [[ $# == 5 ]]; then b=$(realpath "$5/src"); fi
(cd "$tl" && sha256sum -c "$here/desktop.sha256")
mkdir "$out"
cd "$out"
cc=(gcc -std=gnu11 -O2 -Wall -Wextra -Werror -fPIC -I"$mesa/include"
    -I"$mesa/src/gbm/main" -I"$xcb" -I"$tl/composition" -I"$here")
link=(-Wl,-z,now,-z,defs -l:libEGL.so.1 -l:libGLESv2.so.2 -lm)
core=("$here/scene.c" "$here/oracle.c" "$tl/composition/frame.c" "$tl/display/rotate/rotate.c")
"${cc[@]}" -c "${core[@]}" "$here/cpu.c"
obj=(scene.o oracle.o frame.o rotate.o)
sha256sum "${obj[@]}"
if [[ $# == 5 ]]; then
    # Link only. The first-buffer Iris build is dedicated to COMPUTE.
    "${cc[@]}" -shared "${obj[@]}" -Wl,-z,now,-z,defs "$b/egl/libEGL.so.1" \
        "$b/mesa/glapi/es2api/libGLESv2.so.2" -lm -o scene-link.so
    readelf -d scene-link.so | grep NEEDED
fi
"${cc[@]}" "${obj[@]}" cpu.o "${link[@]}" -o cpu
timeout 90s ./cpu | tee smoke.log
wrap=()
for symbol in glEnable glDrawElements glDrawArrays glUniform2i glBlitFramebuffer glFenceSync \
    glClientWaitSync n150_scene_draw n150_scene_submit n150_scene_poll; do
    wrap+=("-Wl,--wrap=$symbol")
done
"${cc[@]}" "${obj[@]}" cpu.o "${wrap[@]}" "$here/faults.c" "${link[@]}" -o reject
for fault in depth blend mesh coverage turn stale draw_sync submit_sync wait; do
    rc=0
    SCENE_FAULT="$fault" timeout 30s ./reject > "$fault.log" || rc=$?
    case $fault in
        depth|blend|mesh|stale) key=bad_light ;;
        coverage) key=bad_msaa ;;
        turn) key=bad_panel ;;
        *) key=HOLD ;;
    esac
    if [[ $key == HOLD ]]; then
        [[ $rc == 3 ]] && grep -qx 'HOLD verified' "$fault.log" || exit 1
    else
        [[ $rc == 2 ]] && grep -Eq "^frame=0 .* $key=[1-9][0-9]*( |$)" "$fault.log" || exit 1
    fi
    printf 'rejected=%s ' "$fault"
    tail -1 "$fault.log"
done
echo 'CPU reference only. Hardware execution unverified.'
