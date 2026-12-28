#!/usr/bin/env bash
# Apply both experimental changes only in a local archive of the reviewed commit.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
ulimit -c 0
d=$(dirname "$(realpath "$0")")
oi=$(realpath "${1:?OI Git root}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
t=gpu-n150/run012
ref=23496f665f88cc4532a569b520abb2e005ac488b
git -C "$oi" archive "$ref" "$t"/{tl10/first,tl11/first,tl11/recovery/preflight,tl12/client,tl12/stop,tl06/display/rotate,tl13/platform} | tar -xf - -C "$work"
cd "$work"
p="$d/receipt-clear.diff"
git apply --check "$p"
git apply --include="$t/tl13/platform/channel.c" "$p"
if bash "$t/tl13/platform/channel.sh" > prior.log 2>&1; then
    echo 'Original code unexpectedly passed'; exit 1
fi
grep -F 'memcmp(&result,&empty,sizeof result)' prior.log |sed -E 's#^.*Assertion#Original assertion reproduced: Assertion#'
git apply --include="$t/tl11/first/providers.c" "$p"
bash "$t/tl13/platform/channel.sh"
bash "$t/tl12/stop/check.sh"
python3 -IB "$d/../oi-check/replay.py" "$work" >actual.txt
grep -q '2 whole stale bundles' actual.txt
grep -q '3072 single-bit changes rejected' actual.txt
git apply -R "$p"
for file in "$t/tl11/first/providers.c" "$t/tl13/platform/channel.c"; do
    git -C "$oi" show "$ref:$file" |cmp - "$file"
done
echo 'Recheck with both hunks on 23496f66: stream 20, STOP 14, correlation, reverse OK'
