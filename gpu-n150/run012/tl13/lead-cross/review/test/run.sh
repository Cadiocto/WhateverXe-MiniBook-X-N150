#!/usr/bin/env bash
# Offline only. The paths can be separate Git archives. Nothing is installed.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
oi=$(realpath "${1:?OI at 23496f66}")
ren=$(realpath "${2:?Renku at 128aaaf3}")
oldoi=$(realpath "${3:?OI at b546bb99}")
oldren=$(realpath "${4:?Renku at 0012e2aa}")
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
for ver in pinned current; do
    o="$oi"; r="$ren"
    if [[ $ver == pinned ]]; then o="$oldoi"; r="$oldren"; fi
    {
        python3 -IB "$d/$ver/check.py" "$r" "$o"
        python3 -IB "$d/$ver/check.py" "$r" "$o" --asan
    } >"$w/$ver.txt"
    cmp "$w/$ver.txt" "$d/../logs/expert-$ver.txt"
    echo "PASS $ver UBSan and ASan+UBSan, exact reference output"
done
python3 -IB "$ren/experiments/run002/evidence/TL18-CROSS/trace/replay.py" "$ren" >"$w/cross"
cmp "$w/cross" "$d/../logs/replay.txt"
(
    cd "$ren"
    c=experiments/run002
    g++ -std=c++17 -Wall -Wextra -Werror -O2 -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie \
        -I"$c/kernel" -I"$c" -I"$c/rcs" -Itests/run002-buffer-lab -Itests/run002-mock tests/run002-iris/vm.cpp -o "$w/vm"
    "$w/vm" >"$w/vm.txt"
)
cmp "$w/vm.txt" "$d/../logs/vm.txt"
python3 -IB "$d/../oi-check/replay.py" "$oi"
r="$oi/gpu-n150/run012/tl13"
python3 -IB "$r/return/test_actual.py" "$r/return/return-18.json"
python3 -IB "$r/return/test_persistent.py"
python3 -IB "$r/stock-return/test_stock.py"
python3 -IB "$r/native/test_audit.py"
bash "$d/pkg-path.sh"
echo 'PASS offline suite. GPU NOT RUN.'
