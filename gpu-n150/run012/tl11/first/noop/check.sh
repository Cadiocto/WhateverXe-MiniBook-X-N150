#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
[[ ! -e /dev/dri && ! -L /dev/dri ]] || exit 77
here=$(realpath "$(dirname "$0")")
# mesa.sh full output, first/check.sh control, staged A0/A1, new output
[[ $# == 4 ]]
f=$(realpath "$here/..")
tree=$(realpath -e "$1")
src=$(realpath -e "$2/tl11/first")
work=$(realpath -e "$3")
out=$(realpath -m "$4")
mkdir "$out"
mkdir "$out/shim"
cp "$here"/{build.py,wait.c,snapshot.c} "$out/shim/"
python3 -B "$out/shim/build.py" "$tree"
flags=(-std=gnu11 -O2 -g -Wall -Wextra -Werror -DCHECK3_FIXTURE -DCHECK3_QUALIFICATION -DCHECK3_LINK_IRIS -DCHECK3_SDK -I"$tree/mesa/include" -I"$src" -I"$f")
b=$tree/build/src
iris=$b/gallium/targets/dri
gles=$b/mesa/glapi/es2api
gcc "${flags[@]}" -Wl,--wrap=ioctl "$here/probe.c" "$src/first.c" "$f/providers.c" \
  "$iris/libgallium-26.2.7.so" "$b/egl/libEGL.so.1" "$gles/libGLESv2.so.2" \
  "-Wl,-rpath,$iris:$b/egl:$gles" -ldl -o "$out/probe"
LD_TRACE_LOADED_OBJECTS=1 "$out/probe" > "$out/loaded"
test_one() {
    timeout 90s env -u LIBGL_ALWAYS_SOFTWARE -u GALLIUM_DRIVER -u INTEL_NO_HW -u INTEL_STUB_GPU_JSON \
       -u N150_SHIM_FAIL LD_PRELOAD="$out/shim/libn150_noop.so" INTEL_STUB_GPU_DEVICE_ID=46d4 \
       MESA_SHADER_CACHE_DISABLE=true mesa_glthread=false DRM_SHIM_DEBUG=1 \
       "$@" "$out/probe" "$out/observed.bin"
}
test_one
test_one N150_SHIM_FAIL=1
for label in A0 A1; do
    bash "$f/followup/check.sh" "$work/$label" "$out/observed.bin"
done
