#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux compile adapter for matching FFmpeg 7, libva 2.22, libdrm 2.4 DSOs.
# A normal development SDK needs no source checkouts (see build.sh).
set -euo pipefail
mkdir "$1"
cd "$1"
fetch_headers() {
    local package=$1 repo=$2 pin=$3 tree=$4
    git init -q "$package"
    git -C "$package" fetch -q --no-tags --depth=1 "https://github.com/$repo.git" "$pin"
    git -C "$package" checkout -q --detach FETCH_HEAD
    [[ $(git -C "$package" rev-parse HEAD) == "$pin" ]]
    [[ $(git -C "$package" rev-parse HEAD^{tree}) == "$tree" ]]
}
fetch_headers ffmpeg FFmpeg/FFmpeg bfc1195a2bc9b3d88cd4d1fddfb23193a6ef08ee 1b7a172a670a09e280ab1e5f34b2c79ad02386c9
fetch_headers va intel/libva 217da1c28336d6a7e9c0c4cb8f1c303968a675f1 00a6f7bdb46ebcb8fdeb4add89782bb6faea821d
fetch_headers libdrm aosp-mirror-neo/platform_external_libdrm aa85ef05e1c3f8a79ef269761119bdc22e52e167 3d40d3a3a98942df2146141a9474bfb6dd5bbde5
(cd ffmpeg && ./configure --disable-x86asm --disable-all --disable-autodetect > ../configure.log)
sed -e 's/@VA_API_MAJOR_VERSION@/1/' -e 's/@VA_API_MINOR_VERSION@/22/' \
    -e 's/@VA_API_MICRO_VERSION@/0/' -e 's/@VA_API_VERSION@/1.22.0/' \
    va/va/va_version.h.in > va/va/va_version.h
ln -s drm/va_drm.h va/va/va_drm.h
