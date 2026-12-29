#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Isolated software reference only. Requires Linux amd64, GCC, Mesa, FFmpeg.
set -euo pipefail
export LC_ALL=C LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export EGL_PLATFORM=surfaceless MESA_SHADER_CACHE_DISABLE=true
unset WAYLAND_DISPLAY DISPLAY MESA_LOADER_DRIVER_OVERRIDE DRI_PRIME INTEL_NO_HW
[[ $(uname -sm) == 'Linux x86_64' && $# == 1 ]]
here=$(dirname "$(realpath "$0")")
r=$(realpath "$here/../..")
out=$(realpath -m "$1")
bash "$here/stage.sh" "$out"
cd "$out/before/display/rotate"
cc=(gcc -std=gnu11 -O2 -Wall -Wextra -Werror -DN150_HOST_ADAPTER -I.
    -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie
    rotate.c "$here/panel.c" -l:libEGL.so.1 -l:libGLESv2.so.2)
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
"${cc[@]}" -DPRIOR -o "$out/prior"
timeout 30s "$out/prior"
cd "$out/gpu-n150/run012/tl06/display/rotate"
(cd ../.. && sha256sum -c "$here/source.sha256")
"${cc[@]}" -o "$out/fixed"
gcc -std=gnu11 -O2 -Wall -Wextra -Werror -DN150_HOST_ADAPTER rotate.c cpu.c \
    -l:libEGL.so.1 -l:libGLESv2.so.2 -o "$out/legacy"
timeout 30s "$out/legacy"
cd "$out"
python3 -IB "$r/tl11/desktop/video.py" "$out"
for kind in h264 hevc vp9 av1; do
    ffmpeg -v error -xerror -nostdin -hwaccel none -threads 1 -i "$kind.mkv" \
        -fps_mode passthrough -threads 1 -f rawvideo -pix_fmt rgba -n "$kind.rgba"
    [[ $(wc -c < "$kind.rgba") == 2949120 ]]
done
timeout 90s ./fixed h264.rgba hevc.rgba vp9.rgba av1.rgba
echo '48 CPU decoded RGBA frames, 110592000 pixel comparisons. No scanout, DRM or VA.'
