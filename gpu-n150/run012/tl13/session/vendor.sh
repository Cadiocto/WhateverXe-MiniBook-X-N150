#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux only. Rebuild the staged player with Mesa and XCB headers, no host ABI
# declarations. Compare only the virtual event clock and deterministic fields.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
unset DISPLAY WAYLAND_DISPLAY
[[ $# == 6 && $(uname -sm) == 'Linux x86_64' ]]
clips=$(realpath -e "$1")
h=$(realpath -e "$2")
mesa=$(realpath -e "$3")
x=$(realpath -e "$4")
host=$(realpath -e "$5")
out=$(realpath -m "$6")
mkdir "$out"
cd "$clips/gpu-n150/run012"
(cd tl11/media && sha256sum --quiet -c ../../tl13/media/after.sha256)
CC=gcc bash tl11/media/build.sh tl06 "$out/plain" "$h" "$mesa" "$x"
printf '%s\n' '#!/usr/bin/env bash' 'exec gcc -DN150_VIDEO_TRACE "$@"' >"$out/cc"
chmod +x "$out/cc"
CC="$out/cc" bash tl11/media/build.sh tl06 "$out/trace" "$h" "$mesa" "$x"
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -Itl11/media -Itl06/composition \
    -I"$h/ffmpeg" -I"$h/va" -I"$h/libdrm" -I"$h/libdrm/include/drm" \
    -I"$mesa/include" -I"$mesa/src/gbm/main" -I"$x" -DN150_VIDEO_TRACE \
    -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie tl13/media/trace-test.c \
    -L"$out/trace" -ln150video -l:libGLESv2.so.2 -l:libEGL.so.1 -l:libgbm.so.1 \
    -l:libxcb.so.1 -l:libxcb-present.so.0 -o "$out/check"
LD_LIBRARY_PATH="$out/trace${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" "$out/check" \
    "$out/counts.csv" > "$out/virtual.csv"
cmp "$out/virtual.csv" "$host/virtual.csv"
python3 -IB tl13/media/account.py "$out/virtual.csv" "$out/counts.csv" > "$out/account.json"
python3 -IB - "$host/account.json" "$out/account.json" <<'PYTEST'
import json, sys
from pathlib import Path
if not __debug__:
    raise RuntimeError('use Python without optimization')
left, right = (json.loads(Path(p).read_text('ascii')) for p in sys.argv[1:])
# getrusage is measured in each process. All other clocks are controlled.
for report in (left, right):
    assert report['account'].pop('cpu_us') >= 0
    assert report['hardware'] == report['scanout'] == 'UNVERIFIED'
assert left == right and right['submitted'] == 300
print('Mesa/XCB headers: plain and trace PASS, 300 virtual events and deterministic accounting match host adapter.')
PYTEST
sha256sum "$out/virtual.csv"
