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
