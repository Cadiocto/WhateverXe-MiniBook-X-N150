#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Compositor EGLImage sibling and storage tests. No X or GPU access.
set -euo pipefail
export LC_ALL=C LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export EGL_PLATFORM=surfaceless MESA_SHADER_CACHE_DISABLE=true
unset WAYLAND_DISPLAY DISPLAY MESA_LOADER_DRIVER_OVERRIDE DRI_PRIME INTEL_NO_HW
[[ $(uname -sm) == 'Linux x86_64' && $# == 1 ]]
here=$(dirname "$(realpath "$0")")
out=$(realpath -m "$1")
bash "$here/stage.sh" "$out"
cc=(gcc -std=gnu11 -O2 -Wall -Wextra -Werror -DN150_HOST_ADAPTER -Icomposition
    -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie
    display/rotate/rotate.c composition/frame.c "$here/target.c" -l:libEGL.so.1 -l:libGLESv2.so.2)
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
cd "$out/before-target"
"${cc[@]}" -DPRIOR -o "$out/prior"
timeout 90s "$out/prior"
cd "$out/before-source"
"${cc[@]}" -DPRIOR_SOURCE -o "$out/prior-source"
timeout 90s "$out/prior-source"
cd "$out/gpu-n150/run012/tl06"
"${cc[@]}" -o "$out/fixed"
timeout 90s "$out/fixed"
