#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Create a fresh TL13 desktop stage with the validated clip path.
set -euo pipefail
export LC_ALL=C
[[ $# == 1 ]]
here=$(dirname "$(realpath "$0")")
out=$(realpath -m "$1")
bash "$here/../../session/stage.sh" "$out"
cd "$out/gpu-n150/run012/tl11/media"
sha256sum --quiet -c ../../tl13/media/after.sha256
mkdir "$out/before-reference"
cp decode.c "$out/before-reference/"
git apply --no-index --whitespace=error-all "$here/reference.diff"
git apply --no-index --check -R "$here/reference.diff"
cp "$here/reference.inc" .
cd ../../tl13/media
git apply --no-index --whitespace=error-all "$here/manifest.diff"
git apply --no-index --check -R "$here/manifest.diff"
cd ../../tl11/media
sha256sum --quiet -c ../../tl13/media/after.sha256
