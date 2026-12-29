#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run after player.sh and stage.sh. No physical X or VA connection.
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
mkdir "$out/pre-silent"
cp tl11/media/{timing.c,present.c} "$out/pre-silent/"
(
    cd "$out/pre-silent"
    git apply --no-index -R -p3 --include=present.c --whitespace=error-all "$here/silent.diff"
    echo '01d635cd690031b2b9fb679fa3fa94bf7bee5631195e9f1489ccb15c555d1c28  present.c' | sha256sum -c -
)
cc=(gcc -std=gnu11 -O2 -Wall -Wextra -Werror -DN150_HOST_ADAPTER
    -Itl11/media -Itl06/composition -I"$h/ffmpeg" -I"$h/va" -I"$h/libdrm"
    -I"$h/libdrm/include/drm" -fsanitize=address,undefined -no-pie -fno-sanitize-recover=all
    -ffunction-sections -Wl,--gc-sections)
link=(tl06/composition/{frame.c,x11.c} -l:libEGL.so.1 -l:libGLESv2.so.2
    -l:libxcb.so.1 -l:libxcb-present.so.0 -l:libgbm.so.1)
for mode in normal trace; do
    flags=()
    if [[ $mode == trace ]]; then flags=(-DN150_VIDEO_TRACE); fi
    echo "Silent player ($mode)"
    gcc -I"$out/pre-silent" "${cc[@]:1}" "${flags[@]}" -DPRIOR "$here/silent.c" "${link[@]}" -o "$out/pre-silent/$mode"
    "$out/pre-silent/$mode"
    "${cc[@]}" "${flags[@]}" "$here/silent.c" "${link[@]}" -o "$out/player/silent-$mode"
    "$out/player/silent-$mode"
done
