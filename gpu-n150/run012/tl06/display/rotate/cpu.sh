#!/bin/bash
set -euo pipefail
out=$(realpath "$1")
mkdir -p "$out"
cd "$(dirname "$0")"
gcc -std=c11 -O2 -Wall -Wextra -Werror -DN150_HOST_ADAPTER \
  rotate.c cpu.c -o "$out/check_rotate" -l:libEGL.so.1 -l:libGLESv2.so.2
env EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
    MESA_SHADER_CACHE_DISABLE=true LP_NUM_THREADS=2 "$out/check_rotate"
