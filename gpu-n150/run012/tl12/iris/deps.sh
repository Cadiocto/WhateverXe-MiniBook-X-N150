#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# CI-only disposable Debian build container.
set -euo pipefail
[[ ${1:-} == tl12-iris-container && $0 == /deps.sh && ${TL12_DISPOSABLE:-} == 1 && ! -e /dev/dri ]]
export DEBIAN_FRONTEND=noninteractive
apt-get update -q -o Acquire::Retries=3
apt-get install -y --no-install-recommends -o Acquire::Retries=3 \
    git ca-certificates build-essential patch meson ninja-build pkg-config \
    python3-mako python3-yaml python3-ply python3-packaging python3-pycparser \
    bison flex libdrm-dev libelf-dev libexpat1-dev libzstd-dev zlib1g-dev \
    libgl1-mesa-dri libegl1 libgles2 libpciaccess-dev libunwind-dev \
    clang-19 llvm-19-dev libclang-19-dev libclang-cpp19-dev libclc-19-dev \
    libclc-19 libllvmspirvlib-19-dev spirv-tools spirv-headers
