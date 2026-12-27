#!/bin/bash
# SPDX-License-Identifier: MIT
# Private tree, no devices, no X server. Requires a staged TL11 view, Rust, Mesa and FFmpeg.
set -euo pipefail
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C MESA_SHADER_CACHE_DISABLE=true
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 EGL_PLATFORM=surfaceless
unset WAYLAND_DISPLAY DISPLAY
here=$(dirname "$(realpath "$0")")
earlier="$here/../../tl09/graphics"
base=$(realpath "$1")
python3 -IB "$here/verify.py" "$base"
out=$(realpath -m "$2")
mkdir "$out"
mkdir "$out/tmp"
export TMPDIR="$out/tmp"
python3 -IB "$earlier/stage.py" "$base/repo" "$out/tl09"
cp -a "$out/tl09" "$out/tl11"
(
    cd "$out/tl11"
    sha256sum -c "$here/tl09.sha256"
    git apply --no-index --whitespace=error-all --check "$here/desktop.diff"
    git apply --no-index --whitespace=error-all "$here/desktop.diff"
    sha256sum -c "$here/tl11.sha256"
    git apply --no-index --whitespace=error-all -R --check "$here/desktop.diff"
)
for stage in before after; do
    candidate="$out/tl09"
    if [[ $stage == after ]]; then candidate="$out/tl11"; fi
    python3 -IB "$here/imports.py" "$base" "$candidate" "$out/imports-$stage" "$stage"
    (cd "$candidate/gpu-n150/run012/tl06/composition" &&
        python3 -IB "$here/frames.py" "$out" "$stage")
done
mkdir "$out/render" "$out/damage"
python3 -IB "$base/inputs/render/tests/check.py" "$candidate" "$base/work/A1" "$out/render"
python3 -IB "$candidate/gpu-n150/run012/tl06/ihd/check.py" "$base/inputs/render/upstream/mos_bufmgr.c" "$base/work/A1"
python3 -IB "$base/inputs/va/check.py" "$candidate" "$base/work/A1"
python3 -IB "$earlier/buffers.py" "$base" "$candidate" "$out/render"
python3 -IB "$earlier/diffcheck.py" "$base" "$candidate" "$out/damage" fixed
bash "$candidate/gpu-n150/run012/tl06/composition/check.sh" "$out/compose"
(cd "$candidate/gpu-n150/run012" &&
    python3 -B -m unittest -v test_front test_jointgate12 test_seat test_video12)
(cd "$candidate/gpu-n150/run011" &&
    python3 -B -m unittest -v test_desk_trial11 test_client test_input11 test_ddx11 test_stream)
python3 -IB "$here/front.py" "$candidate/gpu-n150/run012" "$out"
python3 -IB "$here/video.py" "$out"
echo 'TL11 desktop Linux CPU-only regressions PASS'
