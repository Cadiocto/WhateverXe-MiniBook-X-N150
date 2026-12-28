#!/bin/bash
# SPDX-License-Identifier: MIT
# Linux x86-64 CPU only. Run with the OI git worktree root as the argument.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
ulimit -c 0
dir=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?OI repository root at bee48f32}")
sha=bee48f32d8a4456468d56e40fdc32720b8f3cc5e
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
git -C "$root" archive "$sha" gpu-n150/run012/{tl10/first,tl11/first,tl11/recovery/preflight,tl12/client,tl12/stop,tl13/platform,tl06/display/rotate}|tar xf -
echo "$sha"
git apply --check "$dir/receipt-clear.diff"
git apply --include=gpu-n150/run012/tl13/platform/channel.c "$dir/receipt-clear.diff"
if bash gpu-n150/run012/tl13/platform/channel.sh > "$t/before.log" 2>&1; then
    echo 'Prior API unexpectedly cleared result slot'
    exit 1
fi
grep -F 'Assertion' before.log | grep -F 'memcmp(&result,&empty,sizeof result)'
echo 'Before: duplicate TAKE refused by EPERM, previous reply remains in the output.'
git apply --include=gpu-n150/run012/tl11/first/providers.c "$dir/receipt-clear.diff"
bash gpu-n150/run012/tl13/platform/channel.sh
bash gpu-n150/run012/tl12/stop/check.sh
bash gpu-n150/run012/tl12/client/check.sh > "$t/client.log" 2>&1 || { tail -15 "$t/client.log"; exit 1; }
tail -1 "$t/client.log"
git apply --reverse --check "$dir/receipt-clear.diff"
git apply --reverse "$dir/receipt-clear.diff"
for f in gpu-n150/run012/tl11/first/providers.c gpu-n150/run012/tl13/platform/channel.c; do
    git -C "$root" show "$sha:$f" | cmp - "$f"
done
echo 'After: prior reply cleared. Stream 20/20, STOP, client control, reverse apply PASS. CPU only.'
