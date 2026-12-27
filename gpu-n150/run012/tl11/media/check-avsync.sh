#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# CPU CI, no display or render node. The full player build has its own SDK floor.
# Usage: check-avsync.sh FRESH_OUT [PREBUILT_AVSYNC]
set -euo pipefail
unset DISPLAY WAYLAND_DISPLAY
m=$(cd "$(dirname "$0")" && pwd)
mkdir "$1"
out=$(cd "$1" && pwd)
if [[ $# == 2 ]]; then
    exe=$2
else
    packages=(libavformat libavcodec libavutil libva-drm libva libdrm)
    pkg-config --atleast-version=60.26 libavcodec
    pkg-config --exists "${packages[@]}"
    read -ra flags <<<"$(pkg-config --cflags "${packages[@]}")"
    read -ra libs <<<"$(pkg-config --libs "${packages[@]}")"
    exe=$out/avsync
    "${CC:-gcc}" -std=gnu11 -O2 -Wall -Wextra -Werror -DN150_HOST_ADAPTER \
        -I"$m/../../tl06/composition" "${flags[@]}" "$m/avsync.c" \
        -Wl,-z,now,-z,defs "${libs[@]}" -o "$exe"
fi
"$exe"
ffmpeg -v error -nostdin -xerror -f lavfi -i 'sine=frequency=440:sample_rate=8000:duration=1.44' \
    -f lavfi -i 'testsrc2=size=320x192:rate=25:duration=1.44' -map 0:a -map 1:v \
    -c:a pcm_s16le -c:v libx264 -profile:v high -pix_fmt yuv420p -g 12 -bf 2 \
    -threads 1 -output_ts_offset 36000 -n "$out/movie.mkv"
"$exe" "$out/movie.mkv"
