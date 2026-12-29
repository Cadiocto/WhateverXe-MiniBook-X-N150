#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Standalone upstream Mesa clone. No install or access to a graphics device.
set -euo pipefail
ulimit -c 0
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' && ! -e /dev/dri && ! -L /dev/dri ]] || exit 77
here=$(dirname "$(realpath "$0")")
src=$(realpath -e "$1")
control=$(realpath -e "$2/tl11/first/first.c")
out=$(realpath -m "$3")
no=$(realpath -e "$here/../../../tl11/first/noop")
mkdir "$out"
cd "$out"
git clone -q --no-hardlinks --no-checkout -- "$src" mesa
git -C mesa checkout -q --detach b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae
[[ $(git -C mesa write-tree) == 5d72cf386d359199ed991d1da2930d82620e30e8 ]]
backend=mesa/src/gallium/drivers/iris/i915/iris_kmd_backend.c
echo "8a5faca77b3ad9c13a5431b22a0405bb6c6ba3728eb7158781daef70ce00d2eb  $backend" | sha256sum --check
python3 -IB - "$backend" "$here/observe.inc" <<'PY'
from pathlib import Path
import sys
f = Path(sys.argv[1])
s = f.read_text()
point = '   int ret = i915_gem_execbuf_ioctl('
if s.count(point) != 1:
    raise ValueError('unexpected backend')
f.write_text(s.replace(point,Path(sys.argv[2]).read_text()+point))
PY
meson setup build mesa -Dgallium-drivers=iris -Dvulkan-drivers= -Dplatforms= \
    -Dglx=disabled -Dgbm=enabled -Degl=enabled -Dglvnd=disabled \
    -Dmesa-clc=enabled -Dprecomp-compiler=enabled -Dvideo-codecs= \
    -Dgallium-va=disabled -Dbuildtype=plain -Db_ndebug=true -Dintel-elk=false \
    --wrap-mode=nodownload
dri=src/gallium/targets/dri/libgallium-26.2.7.so
ninja -C build -j"${JOBS:-2}" "$dri" src/egl/libEGL.so.1.0.0 \
    src/mesa/glapi/es2api/libGLESv2.so.2.0.0 > build.log || { tail -50 build.log; exit 1; }
sha256sum "build/$dri"
mkdir shim
cp "$no"/{build.py,wait.c} shim/
sed '/^static unsigned n150_exec_count;/,$d' "$no/snapshot.c" > shim/snapshot.c
cat "$here/metadata.inc" >> shim/snapshot.c
python3 -IB shim/build.py "$out"
sed -n '/^    static const char \*src =$/,/^        .*";$/p' "$control" > compute.inc
b=$out/build/src
build_iris=$out/build/$dri
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -Imesa/include -I. "$here/client.c" \
  "$build_iris" "$b/egl/libEGL.so.1" "$b/mesa/glapi/es2api/libGLESv2.so.2" \
  "-Wl,-rpath,$b/gallium/targets/dri:$b/egl:$b/mesa/glapi/es2api" -ldl -o pair
timeout 90s env -u LIBGL_ALWAYS_SOFTWARE -u GALLIUM_DRIVER -u INTEL_NO_HW -u INTEL_STUB_GPU_JSON \
   LD_PRELOAD="$out/shim/libn150_noop.so" INTEL_STUB_GPU_DEVICE_ID=46d4 \
   LIBGL_DRIVERS_PATH="$b/gallium/targets/dri" MESA_SHADER_CACHE_DISABLE=true \
   mesa_glthread=false DRM_SHIM_DEBUG=1 ./pair 2>&1 | tee pair.log
python3 -IB "$here/verify.py" pair.log
