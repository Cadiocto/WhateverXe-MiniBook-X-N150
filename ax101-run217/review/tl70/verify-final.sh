#!/bin/bash
# Each run must use a separate empty destination. Never write into the delivered ZIP.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
test "$(id -u)" != 0
zip=$(realpath "${1:?final handoff ZIP}")
want=${2:?expected SHA-256}
out=$(realpath -m "${3:?new output directory}")
test "$want" = "$(sha256sum "$zip" | cut -d ' ' -f1)"
mkdir -m 700 "$out"
cd "$out"
unzip -tq "$zip"
unzip -q "$zip" -d kit
cd kit
sha256sum --quiet -c SHA256SUMS
python3 -IB verify-rc5.py
python3 -IB pack-handoff.py . "$out/repacked.zip"
cmp "$out/repacked.zip" "$zip"
bash Rebuild/qualify.sh . "$out/result" 2>&1 | tee "$out/console.log"
grep -Fx ALL_REPLAYS_TL70=PASS "$out/console.log"
bash Rebuild/mixed.sh . "$out/mixed"
unzip -q Logs.zip -d "$out/stored"
diff -qr "$out/mixed" "$out/stored/mixed"
cmp "$out/result/METHODS.tsv" METHODS.tsv
diff -qr "$out/result/Matrix" Matrix
for f in validation.log process.log patch.log pair.log tl66/{installer,source}-{1,2,3}.log; do
    cmp "$out/result/$f" "$out/stored/$f"
done
python3 -IB Rebuild/pack-handoff.py "$out/stored" "$out/logs.zip"
cmp Logs.zip "$out/logs.zip"
unzip -q Screenshots.zip -d "$out/shots"
python3 -IB pack-handoff.py "$out/shots" "$out/shots.zip"
cmp Screenshots.zip "$out/shots.zip"
sha256sum --quiet -c SHA256SUMS
test "$want" = "$(sha256sum "$zip" | cut -d ' ' -f1)"
echo FINAL_TL70=PASS
