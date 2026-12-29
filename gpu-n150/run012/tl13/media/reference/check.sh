#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Private Linux CPU test. Arguments: TL11 clips, FFmpeg/VA/DRM headers, fresh output.
set -euo pipefail
export LC_ALL=C
unset DISPLAY WAYLAND_DISPLAY
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' ]]
here=$(dirname "$(realpath "$0")")
clips=$(realpath -e "$1")
h=$(realpath -e "$2")
out=$(realpath -m "$3")
mkdir "$out"
bash "$here/stage.sh" "$out/stage"
cd "$out/stage/gpu-n150/run012"
(cd tl11/media && sha256sum --quiet -c ../../tl13/media/after.sha256)
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O1 -g -DN150_HOST_ADAPTER -DN150_VIDEO_TRACE
    -Itl11/media -Itl06/composition -I"$h/ffmpeg" -I"$h/va" -I"$h/libdrm"
    -I"$h/libdrm/include/drm" -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie)
libs=(-l:libavformat.so.61 -l:libavcodec.so.61 -l:libavutil.so.59 -l:libva-drm.so.2
      -l:libva.so.2 -l:libdrm.so.2)
gcc -I"$out/stage/before-reference" "${cc[@]:1}" -DPRIOR "$here/compare.c" "${libs[@]}" -o "$out/prior"
"${cc[@]}" "$here/compare.c" "${libs[@]}" -o "$out/after"
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
for codec in h264 hevc vp9 av1; do
    ffmpeg -hide_banner -nostdin -v error -xerror -hwaccel none -threads 1 \
        -i "$clips/$codec.mkv" -map 0:v:0 -an -filter_threads 1 -threads 1 \
        -fps_mode passthrough -pix_fmt nv12 -f rawvideo -n "$out/$codec.nv12"
    "$out/prior" "$codec" "$clips/$codec.mkv" "$out/$codec.nv12"
    "$out/after" "$codec" "$clips/$codec.mkv" "$out/$codec.nv12"
done
bash tl11/media/build.sh tl06 "$out/player" "$h"
python3 -IB tl11/media/check.py "$out/player/probe" "$clips" --avsync "$out/player/avsync"
echo 'CPU decode, synthetic VA transfer and VPP boundary. No iHD or GPU execution.'
