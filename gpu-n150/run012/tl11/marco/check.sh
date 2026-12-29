#!/bin/bash
# Linux Xvfb only. Never use the invoking user's display.
set -euo pipefail
unset DISPLAY WAYLAND_DISPLAY
v=$(dirname "$(realpath "$0")")
out=$(realpath -m "$1")
mkdir "$out"
gcc -std=gnu11 -Wall -Wextra -Werror -O2 "$v/present.c" -lXpresent -lXrender -lX11 -o "$out/run"
"$out/run"
Xvfb -displayfd 3 -nolisten tcp -screen 0 1920x1200x24 -noreset 3>"$out/display" >"$out/Xvfb.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true' EXIT
for n in {1..300}; do
    if [[ -s "$out/display" ]]; then break; fi
    kill -0 "$server"
    sleep 0.1
done
read -r id < "$out/display"
[[ $id =~ ^[0-9]+$ ]]
# Real H.264 CPU decode in presentation order. Keep the stream separate
# from iHD tests, which require an authorized render descriptor.
ffmpeg -v error -nostdin -xerror -f lavfi -i 'testsrc2=size=320x192:rate=25:duration=1.44' \
    -c:v libx264 -pix_fmt yuv420p -g 12 -bf 2 -threads 1 -n "$out/movie.mkv"
ffmpeg -v error -nostdin -xerror -hwaccel none -c:v h264 -i "$out/movie.mkv" \
    -pix_fmt rgb24 -threads 1 -f rawvideo -n "$out/movie.rgb"
test "$(wc -c < "$out/movie.rgb")" -eq 6635520
# Timed pass uses a separate 12 s stream and no XGetImage per frame.
ffmpeg -v error -nostdin -xerror -f lavfi -i 'testsrc2=size=320x192:rate=25:duration=12' \
    -c:v libx264 -pix_fmt yuv420p -g 12 -bf 2 -threads 1 -n "$out/timed.mkv"
ffmpeg -v error -nostdin -xerror -hwaccel none -c:v h264 -i "$out/timed.mkv" \
    -pix_fmt rgb24 -threads 1 -f rawvideo -n "$out/timed.rgb"
test "$(wc -c < "$out/timed.rgb")" -eq 55296000
(
    cd "$out"
    DISPLAY=:$id timeout 120 ./run --private-x movie.rgb timed.rgb
    for trace in client.csv composite.csv; do
        # The existing workflow archives this log. Keep each CSV recoverable.
        echo "BEGIN $trace"
        cat "$trace"
        echo "END $trace"
    done
    python3 -IB "$v/../../tl13/graphics/join.py" client.csv composite.csv
)

# Independent real XCB Present qualification for the two-output queue.
if [[ ${GITHUB_ACTIONS:-} == true && -d results ]]; then
    bash "$v/../../tl13/graphics/window/ci.sh" results >&2
fi
