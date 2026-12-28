#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Private Linux host, no VA display. Inputs: TL11 desktop output,
# fresh directory, FFmpeg/VA/DRM headers, Mesa tree, XCB headers.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
unset DISPLAY WAYLAND_DISPLAY
[[ $# == 5 && $(uname -sm) == 'Linux x86_64' ]]
m=$(dirname "$(realpath "$0")")
r=$(realpath "$m/../..")
desktop=$(realpath -e "$1")
out=$(realpath -m "$2")
h=$(realpath -e "$3")
mesa=$(realpath -e "$4")
x=$(realpath -e "$5")
mkdir "$out"
cd "$out"
(cd "$desktop/tl11" && sha256sum --quiet -c "$r/tl11/desktop/tl11.sha256")
cp -R "$desktop/tl11/gpu-n150/run012/tl06" tl06
cp -R "$r/tl11/media" media
(cd media && sha256sum --quiet -c "$m/before.sha256")
(cd tl06/composition && sha256sum --quiet -c "$r/tl12/desktop/composition.sha256")
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O2 -Imedia -Itl06/composition
    -I"$h/ffmpeg" -I"$h/va" -I"$h/libdrm" -I"$h/libdrm/include/drm"
    -I"$mesa/include" -I"$mesa/src/gbm/main" -I"$x")
"${cc[@]}" -ffunction-sections -Wl,--gc-sections "$m/before.c" media/process.c -o before
./before
(
    cd media
    git apply --no-index --whitespace=error-all "$m/runtime.diff"
    git apply --no-index --check -R "$m/runtime.diff"
    cp "$m"/timeline.{h,inc} .
    sha256sum --quiet -c "$m/after.sha256"
)
(
    cd tl06/composition
    git apply --no-index --unidiff-zero --whitespace=error-all "$m/../graphics/x11.diff"
    echo '4e0777a6db25cb5faeb18b06b8bb4466a683640a5ec2d4b9948dcb91cbb20930  x11.c' | sha256sum -c -
)
printf '%s\n' '#!/usr/bin/env bash' 'exec gcc -DN150_VIDEO_TRACE "$@"' >cc
chmod +x cc
CC="$out/cc" bash media/build.sh tl06 after "$h" "$mesa" "$x"
python3 -IB media/check.py after/probe "$desktop" --avsync after/avsync
python3 -IB media/colors.py after/libn150video.so "$desktop"
"${cc[@]}" -DN150_VIDEO_TRACE -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie \
    "$m/trace-test.c" -Lafter -ln150video -l:libGLESv2.so.2 -l:libEGL.so.1 -l:libgbm.so.1 \
    -l:libxcb.so.1 -l:libxcb-present.so.0 -o trace-test
LD_LIBRARY_PATH="$out/after${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" ASAN_OPTIONS=detect_leaks=0 \
    UBSAN_OPTIONS=halt_on_error=1 ./trace-test > virtual.csv
python3 -IB "$m/metrics.py" virtual.csv --test
python3 -IB "$m/metrics.py" virtual.csv > virtual.json
echo 'CPU decode, VPP and Present models only. No GPU or physical display tested.'
