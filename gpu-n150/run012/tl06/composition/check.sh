#!/bin/bash
set -euo pipefail
out=$(realpath "$1")
mkdir -p "$out"
cd "$(dirname "$0")"
python3 -IB build_test.py "$out/cpu.c"
gcc -std=c11 -O2 -Wall -Wextra -Werror -I. -I../display/rotate -DN150_HOST_ADAPTER \
  frame.c x11.c ../display/rotate/rotate.c "$out/cpu.c" -Wl,-z,now,-z,defs -o "$out/check" \
  -l:libEGL.so.1 -l:libGLESv2.so.2 -l:libgbm.so.1 -l:libxcb.so.1 \
  -l:libxcb-dri3.so.0 -l:libxcb-present.so.0
readelf -d "$out/check" | grep NEEDED
env EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
    MESA_SHADER_CACHE_DISABLE=true LP_NUM_THREADS=2 "$out/check"
