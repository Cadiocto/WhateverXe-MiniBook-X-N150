#!/bin/bash
# Linux-only, all external communication modeled or local AF_UNIX socketpair.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C MESA_SHADER_CACHE_DISABLE=true
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 EGL_PLATFORM=surfaceless
unset WAYLAND_DISPLAY DISPLAY
here=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
mkdir "$out/temp"
export TMPDIR="$out/temp"
project=$(realpath "${3:-$root/repo}")
candidate="$out/candidate"
python3 -IB "$here/stage.py" "$project" "$candidate"
for version in original fixed;do
  repo="$project"
  if [[ $version == fixed ]]; then repo=$candidate; fi
  mkdir "$out/$version"
  python3 -IB "$here/diffcheck.py" "$root" "$repo" "$out/$version" "$version"
done
v="$candidate/gpu-n150/run012/tl06"
bash "$v/composition/check.sh" "$out/composition"
bash "$v/display/rotate/cpu.sh" "$out/panel"
python3 -IB "$v/ihd/check.py" "$root/inputs/render/upstream/mos_bufmgr.c" "$root/work/A1"
python3 -IB "$root/inputs/va/check.py" "$candidate" "$root/work/A1"
cd "$candidate/gpu-n150/run012"
python3 -B -m unittest -v test_front test_jointgate12 test_seat test_video12
cd ../run011
python3 -B -m unittest -v test_desk_trial11 test_client test_input11 test_ddx11 test_stream
