#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Create an isolated user-space source tree. No system libraries are replaced.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
r=$(realpath "$here/../..")
out=$(realpath -m "${1:?new directory}")
mkdir "$out"
cd "$out"
p=gpu-n150/run012/tl06
mkdir -p "$p/display/rotate" "$p/composition"
cp "$r"/tl06/display/rotate/{rotate.c,rotate.h,hostgl.h,cpu.c} "$p/display/rotate/"
cp "$r"/tl06/composition/{frame.c,composition.h,host_abi.h,x11.c,wire.h} "$p/composition/"
for patch in "$r/tl09/graphics/graphics.diff" "$r/tl11/desktop/desktop.diff"; do
    git apply --no-index --whitespace=error-all --include="$p/display/rotate/*" --include="$p/composition/*" "$patch"
    git apply --no-index --check -R --include="$p/display/rotate/*" --include="$p/composition/*" "$patch"
done
cd "$p"
(cd composition && sha256sum --quiet -c "$r/tl12/desktop/composition.sha256")
sha256sum --quiet -c "$r/tl11/desktop2/before.sha256"
git apply --no-index --whitespace=error-all "$r/tl11/desktop2/damage.diff"
git apply --no-index --check -R "$r/tl11/desktop2/damage.diff"
sha256sum --quiet -c "$r/tl11/desktop2/after.sha256"
(
    cd composition
    git apply --no-index --unidiff-zero --whitespace=error-all "$r/tl13/graphics/x11.diff"
    git apply --no-index --unidiff-zero --check -R "$r/tl13/graphics/x11.diff"
    echo '4e0777a6db25cb5faeb18b06b8bb4466a683640a5ec2d4b9948dcb91cbb20930  x11.c' | sha256sum --quiet -c -
)
cp -R . "$out/before"
cd ..
mkdir -p tl11/media tl12/desktop tl13/media
cp "$r"/tl11/media/*.{c,h,sh,py} tl11/media/
cp "$r"/tl12/desktop/frames.py tl12/desktop/
cp "$r"/tl13/media/{metrics.py,timeline.inc,timeline.h,after.sha256,trace-test.c} tl13/media/
(
    cd tl13/media
    git apply --no-index --whitespace=error-all "$here/media.diff"
    git apply --no-index --check -R "$here/media.diff"
    git apply --no-index --unidiff-zero --whitespace=error-all "$here/account.diff"
    git apply --no-index --unidiff-zero --check -R "$here/account.diff"
    git apply --no-index --whitespace=error-all "$here/bounds.diff"
    git apply --no-index --check -R "$here/bounds.diff"
    cp "$here/account.py" .
)
(
    cd tl11/media
    sha256sum --quiet -c "$r/tl13/media/before.sha256"
    git apply --no-index --whitespace=error-all "$r/tl13/media/runtime.diff"
    git apply --no-index --check -R "$r/tl13/media/runtime.diff"
    git apply --no-index --whitespace=error-all "$here/seek.diff"
    git apply --no-index --check -R "$here/seek.diff"
    git apply --no-index --whitespace=error-all "$here/fractional.diff"
    git apply --no-index --check -R "$here/fractional.diff"
    cp ../../tl13/media/timeline.{h,inc} .
    sha256sum --quiet -c ../../tl13/media/after.sha256
)
git apply --no-index --whitespace=error-all "$here/drop-peak.diff"
git apply --no-index --check -R "$here/drop-peak.diff"
(
    cd tl11/media
    cp ../../tl13/media/timeline.{h,inc} .
    sha256sum --quiet -c ../../tl13/media/after.sha256
)
git apply --no-index --whitespace=error-all "$here/silent.diff"
git apply --no-index --check -R "$here/silent.diff"
echo '24d0521f90f7302b6e4757fa89815951ed5274f2cc7923e404861d8b2daafd2e  tl11/media/colors.c' | sha256sum --quiet -c -
git apply --no-index --whitespace=error-all "$here/../media/opaque/opaque.diff"
git apply --no-index --check -R "$here/../media/opaque/opaque.diff"
(cd tl11/media && sha256sum --quiet -c ../../tl13/media/after.sha256)
cd tl06/display/rotate
git apply --no-index --whitespace=error-all "$here/rotate.diff"
git apply --no-index --check -R "$here/rotate.diff"
sha256sum --quiet -c "$here/panel.sha256"
cd ../..
cp -R . "$out/before-target"
git apply --no-index --unidiff-zero --whitespace=error-all "$here/target.diff"
git apply --no-index --unidiff-zero --check -R "$here/target.diff"
sha256sum --quiet -c "$here/target.sha256"
cp -R . "$out/before-source"
git apply --no-index --unidiff-zero --whitespace=error-all "$here/source.diff"
git apply --no-index --unidiff-zero --check -R "$here/source.diff"
sha256sum --quiet -c "$here/source.sha256"
