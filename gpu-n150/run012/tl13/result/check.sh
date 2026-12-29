#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Compare the unmodified commit and the proposed provider change in scratch.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
d=$(dirname "$(realpath "$0")")
root=$(realpath "$d/../../../..")
t=gpu-n150/run012
cross=$root/$t/tl13/lead-cross
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=142dc1ac616d6458799b731738d82be8e590c2c0
git -C "$root" archive "$base" "$t"/{tl10/first,tl11/first,tl11/recovery/preflight,tl12/client,tl12/stop,tl06/display/rotate,tl13/platform} | tar -xf - -C "$tmp"
for mode in original patched; do
    echo "$mode $base"
    if [[ $mode == patched ]]; then
        (cd "$tmp" && git apply "$cross/check/receipt-clear.diff")
    fi
    python3 -IB "$cross/review/oi-check/replay.py" "$tmp"
    python3 -IB "$d/test.py" "$tmp"
done
