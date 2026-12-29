#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux only. Reproduce the seven old matches from immutable Git blobs.
set -euo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
[[ $(uname -s) == Linux && $# -le 1 ]] || exit 2
if [[ $# == 1 ]]; then
    [[ -n $1 ]] || exit 2
    archive=$(realpath -e "$1")
fi
root=$(git -C "$(dirname "$(realpath "$0")")" rev-parse --show-toplevel)
cd "$root"
old=142dc1ac616d6458799b731738d82be8e590c2c0
r=gpu-n150/run012/tl13/return
p="$r/inventory"
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git archive "$old" "$p" gpu-n150/run012/tl11/recovery/preflight | tar -xf - -C "$w"
cp "$p/test_route.py" "$w/$p/"
if python3 -IB "$w/$p/test_route.py" TestRoute.test_bad_match >"$w/prior" 2>&1; then
    echo 'Prior code unexpectedly accepted the regression suite' >&2
    exit 1
fi
grep -qx 'FAILED (failures=7)' "$w/prior"
test "$(grep -c "^AssertionError: 'one-root-disk-match' == 'one-root-disk-match'" "$w/prior")" = 7
grep '^FAIL: test_bad_match' "$w/prior"
echo "Prior $old, seven unintended ESP matches."
for file in "$p/test_delta.py" "$p/test_route.py" "$r/test_persistent.py" "$r/../stock-return/test_stock.py"; do
    python3 -IB "$file" -v >"$w/out" 2>&1 || { cat "$w/out" >&2; exit 1; }
    echo "$file"
    sed -E '/^Ran [0-9]+ tests? in /s/ in .*$//; /^$/d; /^-+$/d' "$w/out"
done
if [[ $# == 1 ]]; then
    python3 -IB "$r/collect.py" . "$archive" 386e547ca52306a94b0b39ac4ec06bc897ed4d94 52354483644 1 > "$w/replay"
    cmp "$w/replay" "$r/return-18.json"
    echo "OVMF 18 JSON reproduced from original run 52354483644, attempt 1."
fi
python3 -IB "$r/test_actual.py" "$r/return-18.json"
python3 -IB "$r/../stock-return/pack.py" "$w/OI-N150-STOCK-RETURN-RU.zip"
python3 -IB "$w/OI-N150-STOCK-RETURN-RU.zip" --verify
echo 'CPU fixtures and previously collected OVMF stock report only. No physical return. HOLD.'
