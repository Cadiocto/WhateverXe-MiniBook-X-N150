#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Given panel.sh and player.sh outputs, compare only the decoder change.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
unset DISPLAY WAYLAND_DISPLAY
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' ]]
here=$(dirname "$(realpath "$0")")
clips=$(realpath -e "$1")
h=$(realpath -e "$2")
out=$(realpath -e "$3")
cd "$clips/gpu-n150/run012"
(cd tl11/media && sha256sum --quiet -c ../../tl13/media/after.sha256)
mkdir "$out/baseline"
cp tl11/media/{avsync.c,decode.c} "$out/baseline/"
(
    cd "$out/baseline"
    git apply --no-index -R -p3 --include=decode.c --whitespace=error-all "$here/drop-peak.diff"
    echo '5f25e0dba3e1c080e21332c390805a70f518b97e2d30fbb843c87ab64bec4c66  decode.c' | sha256sum -c -
    mkdir ../pre-peak
    cp avsync.c decode.c ../pre-peak/
    git apply --no-index -R --include=decode.c --whitespace=error-all "$here/fractional.diff"
    echo '7a14ab4dddae8bfe80fe0b47599640e999b13826ce24b1cb151dfea6134d4345  decode.c' | sha256sum -c -
)
cc=(-std=gnu11 -O2 -Wall -Wextra -Werror -DN150_HOST_ADAPTER
    -Itl11/media -Itl06/composition -I"$h/ffmpeg" -I"$h/va" -I"$h/libdrm"
    -I"$h/libdrm/include/drm")
libs=(-l:libavformat.so.61 -l:libavcodec.so.61 -l:libavutil.so.59 -l:libva-drm.so.2
    -l:libva.so.2 -l:libdrm.so.2)
flags=(-fsanitize=address,undefined -no-pie -fno-sanitize-recover=all)
gcc "${cc[@]}" -DN150_MEDIA_TEST -DN150_VIDEO_TRACE "$out/baseline/decode.c" \
    tl11/media/{process.c,colors.c,present.c} tl06/composition/{frame.c,x11.c} \
    tl06/display/rotate/rotate.c "${libs[@]}" -l:libGLESv2.so.2 -l:libEGL.so.1 -l:libgbm.so.1 \
    -l:libxcb.so.1 -l:libxcb-dri3.so.0 -l:libxcb-present.so.0 -o "$out/baseline/probe"
gcc -I"$out/baseline" "${cc[@]}" "${flags[@]}" -DPRIOR "$here/fractional.c" \
    "${libs[@]}" -o "$out/baseline/audio"
gcc -I"$out/pre-peak" "${cc[@]}" "${flags[@]}" -DN150_VIDEO_TRACE -DBEFORE_PEAK \
    "$here/fractional.c" "${libs[@]}" -o "$out/pre-peak/audio"
gcc "${cc[@]}" "${flags[@]}" -DN150_VIDEO_TRACE "$here/fractional.c" "${libs[@]}" -o "$out/player/audio"
echo 'PRIOR nearest microsecond'
python3 -IB "$here/fractional.py" "$out/baseline/probe" "$out/baseline/audio" "$clips" --prior
echo 'PRIOR fractional timestamps, untracked pre-VPP peak'
python3 -IB "$here/fractional.py" "$out/player/probe" "$out/pre-peak/audio" "$clips"
echo 'FIXED native seek, first eligible microsecond'
python3 -IB "$here/fractional.py" "$out/player/probe" "$out/player/audio" "$clips"
