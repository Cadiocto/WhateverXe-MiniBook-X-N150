#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux x86_64 software player qualification after panel.sh.
# Usage: bash player.sh PANEL_OUTPUT TL11_MEDIA_HEADERS FRESH_OUT
set -euo pipefail
export LC_ALL=C
unset DISPLAY WAYLAND_DISPLAY
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' ]]
here=$(dirname "$(realpath "$0")")
clips=$(realpath -e "$1")
headers=$(realpath -e "$2")
out=$(realpath -m "$3")
mkdir "$out"
cd "$clips/gpu-n150/run012"
(cd tl11/media && sha256sum --quiet -c ../../tl13/media/after.sha256)
printf '%s\n' '#!/usr/bin/env bash' 'exec gcc -DN150_VIDEO_TRACE "$@"' >"$out/cc"
chmod +x "$out/cc"
CC="$out/cc" bash tl11/media/build.sh tl06 "$out/player" "$headers"
python3 -IB tl11/media/check.py "$out/player/probe" "$clips" --avsync "$out/player/avsync"
python3 -IB "$here/seek.py" "$out/player/probe" "$clips"
bash "$here/silent.sh" "$clips" "$headers" "$out"
bash "$here/fractional.sh" "$clips" "$headers" "$out"
python3 -IB tl11/media/colors.py "$out/player/libn150video.so" "$clips"
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -Itl11/media -Itl06/composition \
    -I"$headers/ffmpeg" -I"$headers/va" -I"$headers/libdrm" -I"$headers/libdrm/include/drm" \
    -DN150_HOST_ADAPTER -DN150_VIDEO_TRACE -fsanitize=address,undefined \
    -fno-sanitize-recover=all -no-pie tl13/media/trace-test.c -L"$out/player" -ln150video \
    -l:libGLESv2.so.2 -l:libEGL.so.1 -l:libgbm.so.1 -l:libxcb.so.1 -l:libxcb-present.so.0 \
    -o "$out/trace-test"
LD_LIBRARY_PATH="$out/player${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" ASAN_OPTIONS=detect_leaks=0 \
    UBSAN_OPTIONS=halt_on_error=1 "$out/trace-test" "$out/counts.csv" > "$out/virtual.csv"
python3 -IB tl13/media/metrics.py "$out/virtual.csv" --test
python3 -IB tl13/media/metrics.py "$out/virtual.csv" > "$out/virtual.json"
python3 -IB tl13/media/account.py "$out/virtual.csv" "$out/counts.csv" > "$out/account.json"
python3 -IB - "$out/account.json" <<'PYTEST'
import json,sys
full=json.load(open(sys.argv[1]))
report=full['account']
assert report['max_drop_late_us']==0 and report['max_late_us']==2400
assert full['cadence']['repeated_ust_msc']==full['cadence']['longest_ust_msc_repeat']==1
assert full['cadence']['absolute_ust_step_minus_video_step_us']['maximum']==40000
assert full['cadence']['longest_non_skip_interval']==dict(first_serial=10,last_serial=13,
    ust_gap_us=120000,pts_gap_us=120000,excess_us=0,submit_gap_us=120000,
    before_vpp=0,ready_before_x=1,server_skip=2)
assert full['cadence']['largest_positive_excess']==dict(first_serial=84,last_serial=85,
    ust_gap_us=80000,pts_gap_us=40000,excess_us=40000,submit_gap_us=40000,
    before_vpp=0,ready_before_x=0,server_skip=0)
assert report['ready_before_x']==1 and report['server_skip']==3 and report['eligible']==301
assert report['longest_loss']==3 and report['loss_runs']==2 and report['completed_non_skip']==297
print('Player accounting: 301 eligible, 1 local ready drop, 3 server skips, 297 non-skip completions')
PYTEST
echo 'CPU decoder, software color conversion and synthetic VA, XCB, Present and audio only.'
