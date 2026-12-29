#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux-only SDK and private Iris build. Never install this DSO as desktop Mesa.
set -euo pipefail
export LC_ALL=C
[[ $# == 3 || $# == 4 ]]
[[ $(uname -sm) == 'Linux x86_64' ]]
here=$(dirname "$(realpath "$0")")
repo=$(realpath "$1")
control=$(realpath "$2")
out=$(realpath -m "$3")
mode=${4:-objects}
case $mode in objects|full) ;; *) exit 2 ;; esac
pin=b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae
mkdir "$out"
git clone -q --no-hardlinks --no-checkout -- "$repo" "$out/mesa"
cd "$out/mesa"
git checkout -q --detach "$pin"
[[ $(git rev-parse HEAD) == "$pin" ]]
git apply --index --whitespace=error-all "$here/mesa-26.2.7.diff"
git apply --index --reverse --check "$here/mesa-26.2.7.diff"
[[ $(git write-tree) == 218811fee8fcf9611381ce291ef1d504e404f42d ]]
git write-tree
src="$control/tl11/first"
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -DCHECK3_QUALIFICATION -DCHECK3_SDK \
    -Iinclude -c "$src/first.c" -o "$out/sdk.o"
cmp "$control/strict.o" "$out/sdk.o"
sha256sum "$out/sdk.o" "$here/mesa-26.2.7.diff"
cd "$out"
meson setup build mesa -Dgallium-drivers=iris -Dvulkan-drivers= -Dplatforms= \
    -Dglx=disabled -Dgbm=enabled -Degl=enabled -Dglvnd=disabled \
    -Dmesa-clc=enabled -Dprecomp-compiler=enabled -Dvideo-codecs= \
    -Dgallium-va=disabled -Dbuildtype=plain -Db_ndebug=true -Dintel-elk=false \
    --wrap-mode=nodownload
objects=(src/gallium/drivers/iris/libiris.a.p/iris_{fence,draw,context,bufmgr,batch}.c.o
    src/gallium/drivers/iris/libiris.a.p/i915_iris_kmd_backend.c.o)
ninja -C build -j"${JOBS:-2}" "${objects[@]}"
(cd build && sha256sum "${objects[@]}")
nm -g --defined-only "build/${objects[0]}" | grep ' T n150_iris_check3_v1$'
if [[ $mode == full ]]; then
    target=src/gallium/targets/dri/libgallium-26.2.7.so
    egl=src/egl/libEGL.so.1.0.0
    gles=src/mesa/glapi/es2api/libGLESv2.so.2.0.0
    ninja -C build -j"${JOBS:-2}" "$target" "$egl" "$gles"
    sha256sum "build/$target" "build/$egl" "build/$gles"
    bash "$here/transport.sh" "$src" "$out/linked" "$out/build/$target"
fi
