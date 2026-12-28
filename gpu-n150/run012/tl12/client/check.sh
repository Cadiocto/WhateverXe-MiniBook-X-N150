#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux control. No OpenIndiana or hardware claims.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
bash "$here/stage.sh" "$dir/src"
bash "$dir/src/build.sh" "$dir/client" "$dir/src.sha256" linux-control "$here/../../tl06/display/rotate"
if python3 -IB "$here/review.py" "$dir/client" > "$dir/native.log" 2>&1; then
    echo "Linux accepted for native" >&2
    exit 1
fi
grep -Fq 'guest platform' "$dir/native.log"
# The same objects with the compiler search path observed on OI #8 must
# still fail static validation. Do not execute the negative-control DSO.
(
    cd "$dir/src"
    cp -R "$dir/client" "$dir/path-control"
    so=qualification-capture.so
    /usr/bin/ld -shared -z noexecstack -z defs -z text -z now \
        -rpath /usr/gcc/14/lib/amd64 -o "$dir/path-control/$so" \
        first.o providers.o -l:libEGL.so.1 -l:libGLESv2.so.2 -ldl -lc
    cd "$dir/path-control"
    sha256sum "$so" > elf.sha256
)
if python3 -IB "$here/review.py" "$dir/path-control" linux-control > "$dir/bad.log" 2>&1; then
    echo "Compiler search path accepted" >&2
    exit 1
fi
grep -Fq 'ValueError: client isolation' "$dir/bad.log"
echo "Compiler search path rejected, clean DSO accepted on Linux."
