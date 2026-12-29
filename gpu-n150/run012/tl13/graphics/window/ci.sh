#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Keep the normal Marco server and result CSV separate from the window run.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_OS:-} == Linux ]]
here=$(dirname "$(realpath "$0")")
results=$(realpath -e "$1")
tmp=$(mktemp -d "${RUNNER_TEMP:?}/n150-window.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
# The existing Present workflow already refreshed apt indexes and installed
# Xvfb. Extract headers and xauth privately without altering installed libs.
mkdir headers
apt-get -q -o Acquire::Retries=3 download xauth libegl-dev libgles-dev libgbm-dev \
    libglvnd-core-dev libgl-dev libxcb1-dev libxcb-dri3-dev libxcb-present-dev libxcb-sync-dev \
    libxcb-randr0-dev libxcb-xfixes0-dev libxcb-render0-dev libxcb-shape0-dev
for pkg in ./*.deb; do dpkg-deb -x "$pkg" headers; done
sha256sum ./*.deb > "$results/window-packages.txt"
export PATH="$tmp/headers/usr/bin:$PATH"
include="$tmp/headers/usr/include"
bash "$here/xvfb.sh" "$include" "$include" "$tmp/window" 2>&1 | tee "$results/window.log"
