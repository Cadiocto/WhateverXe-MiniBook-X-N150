#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Private software VPP test. Inputs follow ../reference/check.sh.
set -euo pipefail
export LC_ALL=C
unset DISPLAY WAYLAND_DISPLAY
[[ $# == 3 && $(uname -sm) == 'Linux x86_64' ]]
here=$(dirname "$(realpath "$0")")
clips=$(realpath -e "$1")
h=$(realpath -e "$2")
out=$(realpath -m "$3")
mkdir "$out"
bash "$here/../reference/stage.sh" "$out/stage"
cd "$out/stage/gpu-n150/run012"
# Keep the existing VA lifetime fixture, except its own test main and the
# 1920x1080-specific parameter check. The probe checks 320x192 input instead.
sed '/^int main(void)/,$d; /^VAStatus vaCreateBuffer(/,/^}/d' tl11/media/vpp-state.c > "$out/vpp-fixture.inc"
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O1 -g -I"$out" -Itl11/media
    -I"$h/va" -I"$h/libdrm" -I"$h/libdrm/include/drm" -fsanitize=address,undefined
    -fno-sanitize-recover=all -no-pie "$here/probe.c" tl11/media/process.c)
"${cc[@]}" -DPRIOR "$here/../../../tl11/media/colors.c" -l:libva.so.2 -o "$out/prior"
"${cc[@]}" tl11/media/colors.c -l:libva.so.2 -o "$out/after"
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
vf='scale=1920:1152:flags=neighbor:in_color_matrix=bt601:in_range=tv:out_range=pc,format=bgra,pad=1920:1200:0:24:black'
for codec in h264 hevc vp9 av1; do
    cmd=(ffmpeg -hide_banner -nostdin -v error -xerror -hwaccel none -threads 1
        -i "$clips/$codec.mkv" -map 0:v:0 -an -filter_threads 1 -threads 1 -fps_mode passthrough)
    raw="$out/$codec.nv12"
    "${cmd[@]}" -pix_fmt nv12 -f rawvideo -n "$raw"
    python3 -IB - "$clips/$codec.json" "$raw" <<'PY'
import hashlib, json, pathlib, sys
path = pathlib.Path(sys.argv[1])
meta = json.loads(path.read_text())
if (hashlib.sha256(path.with_suffix('.mkv').read_bytes()).hexdigest() != meta['sha256']
        or len(meta['streams']) != 1 or meta['streams'][0]['codec_name'] != path.stem):
    raise SystemExit('wrong clip or manifest')
expected = meta['nv12_sha256']
frames = pathlib.Path(sys.argv[2]).read_bytes()
size = 320*192*3//2
if len(frames) != 12*size or expected != [
        hashlib.sha256(frames[i:i+size]).hexdigest() for i in range(0,len(frames),size)]:
    raise SystemExit('invalid NV12 fixture')
PY
    for test in prior after; do
        "${cmd[@]}" -vf "$vf" -pix_fmt bgra -f rawvideo pipe:1 | "$out/$test" "$codec" "$raw"
    done
done
echo 'CPU frames and simulated VA calls only. No iHD, dma-buf import or display execution.'
