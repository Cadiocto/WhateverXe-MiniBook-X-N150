#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Private host copies. The original TL11 and TL12 fixtures remain byte-for-byte unchanged.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
here=$(dirname "$(realpath "$0")")
root=$(realpath "$here/../../../..")
run="$root/gpu-n150/run012"
work=$(realpath -m "${1:?new output directory}")
mkdir "$work"
cd "$work"
python3 -IB "$run/tl09/graphics/stage.py" "$root" "$work/stage"
(
    cd stage
    sha256sum --quiet -c "$run/tl11/desktop/tl09.sha256"
    git apply --no-index --whitespace=error-all "$run/tl11/desktop/desktop.diff"
    sha256sum --quiet -c "$run/tl11/desktop/tl11.sha256"
)
src="$work/stage/gpu-n150/run012/tl06/composition"
cd "$src"
sha256sum --quiet -c "$run/tl12/desktop/composition.sha256"
cp "$run/tl12/desktop/dri3.c" .
echo '4543fa6bfd3548298a211c661834420159dc62d10119fe39267b4d113fd2ac6e  dri3.c' | sha256sum -c -
cc=(gcc -std=gnu11 -O2 -Wall -Wextra -Werror -I. -Wl,-z,now,-z,defs
    -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie)
libs=(-l:libxcb.so.1 -l:libxcb-present.so.0 -l:libxcb-dri3.so.0)
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
"${cc[@]}" dri3.c x11.c "${libs[@]}" -o "$work/reference"
timeout 15s "$work/reference"
git apply --no-index --unidiff-zero --whitespace=error-all "$here/dri3.diff"
"${cc[@]}" -DBEFORE dri3.c x11.c "${libs[@]}" -o "$work/before"
timeout 15s "$work/before"
git apply --no-index --unidiff-zero --whitespace=error-all "$here/x11.diff"
sha256sum --quiet -c - <<'EOF'
4e0777a6db25cb5faeb18b06b8bb4466a683640a5ec2d4b9948dcb91cbb20930  x11.c
6853092fed411d925577265b2f6bd05539db7a7d62ef7df4a755aac6a55053b0  dri3.c
EOF
git apply --no-index --unidiff-zero --whitespace=error-all --check -R "$here/x11.diff" "$here/dri3.diff"
"${cc[@]}" dri3.c x11.c "${libs[@]}" -o "$work/after"
timeout 15s "$work/after"
for i in {2..32}; do timeout 15s "$work/after" >/dev/null; done
echo '32 iterations with ASan and UBSan, no real EGL/GPU.'
sha256sum x11.c dri3.c
