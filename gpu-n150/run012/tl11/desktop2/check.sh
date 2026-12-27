#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux host with vendor headers and Mesa llvmpipe. No display, no DRM node.
set -euo pipefail
[[ $# == 5 || $# == 6 ]]
[[ $(uname -sm) == 'Linux x86_64' ]]
export LC_ALL=C LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export EGL_PLATFORM=surfaceless MESA_SHADER_CACHE_DISABLE=true
unset WAYLAND_DISPLAY DISPLAY MESA_LOADER_DRIVER_OVERRIDE DRI_PRIME INTEL_NO_HW
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1/gpu-n150/run012/tl06")
mesa=$(realpath "$2")
xcb=$(realpath "$3")
out=$(realpath -m "$4")
render=$(realpath "$5")
[[ -f $mesa/include/GLES3/gl31.h && -f $mesa/src/gbm/main/gbm.h && -f $xcb/xcb/present.h ]]
if [[ $# == 6 ]]; then build=$(realpath "$6/src"); fi
mkdir "$out"
cd "$out"
# Patch a private copy. Avoid discovering or writing a containing Git worktree.
mkdir -p tl/composition tl/display/rotate
cp "$src/composition/"{frame.c,composition.h} tl/composition/
cp "$src/display/rotate/"{rotate.c,rotate.h,hostgl.h} tl/display/rotate/
(
    cd tl
    sha256sum -c "$here/before.sha256"
    git init -q
    git add composition display
    git apply --index --check --whitespace=error-all "$here/damage.diff"
    git apply --index --whitespace=error-all "$here/damage.diff"
    git apply --index --check -R "$here/damage.diff"
    git diff --exit-code
    sha256sum -c "$here/after.sha256"
)
cc=(gcc -std=gnu11 -O2 -Wall -Wextra -Werror -fPIC -I"$mesa/include"
    -I"$mesa/src/gbm/main" -I"$xcb" -I"$out/tl/composition" -I"$here" -I"$render")
link=(-Wl,-z,now,-z,defs -l:libEGL.so.1 -l:libGLESv2.so.2 -lm)
core=(tl/composition/frame.c tl/display/rotate/rotate.c "$here/canvas.c" "$render/scene.c")
"${cc[@]}" -c "${core[@]}" "$here/cpu.c"
obj=(frame.o rotate.o canvas.o scene.o)
sha256sum "${obj[@]}"
if [[ $# == 6 ]]; then
    # Link only. The first-buffer Iris build is dedicated to COMPUTE.
    "${cc[@]}" -shared "${obj[@]}" -Wl,-z,now,-z,defs "$build/egl/libEGL.so.1" \
        "$build/mesa/glapi/es2api/libGLESv2.so.2" -lm -o canvas-link.so
    readelf -d canvas-link.so | grep NEEDED
fi
"${cc[@]}" "${obj[@]}" cpu.o "${link[@]}" -o cpu
timeout 90s ./cpu | tee smoke.log
wrap=()
for symbol in glClearBufferfv glBlitFramebuffer glScissor glFenceSync glClientWaitSync glWaitSync \
    n150_draw_damage n150_canvas_submit n150_canvas_poll n150_canvas_window; do
    wrap+=("-Wl,--wrap=$symbol")
done
"${cc[@]}" "${obj[@]}" cpu.o "${wrap[@]}" "$here/faults.c" "${link[@]}" -o reject
for fault in fill scroll edge age rotation fence wait layer producer_wait layer_wait; do
    rc=0
    CANVAS_FAULT="$fault" timeout 90s ./reject > "$fault.log" 2>&1 || rc=$?
    case $fault in
        fence|wait|producer_wait|layer_wait)
            [[ $rc == 3 ]] && grep -qx 'HOLD verified' "$fault.log" || exit 1 ;;
        *)
            [[ $rc == 2 ]] && grep -q '^mismatch frame=' "$fault.log" || exit 1 ;;
    esac
    printf 'rejected=%s ' "$fault"
    grep -E '^(mismatch frame=|HOLD verified)' "$fault.log"
done
# Regression of the existing two-context full-frame EGLImage path after patching.
"${cc[@]}" frame.o rotate.o "$render"/{scene.c,oracle.c,cpu.c} "${link[@]}" -o scene
timeout 90s ./scene > scene.log
tail -1 scene.log
echo 'CPU reference only. No Iris, Present, Xorg, input device or physical scanout tested.'
