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
grep -Fx ALL_REPLAYS_TL74=PASS "$out/console.log"
bash Rebuild/incident.sh . "$out/incident" 2>&1 |tee "$out/systems.log"
bash Rebuild/mixed.sh . "$out/mixed"
unzip -q Logs.zip -d "$out/stored"
for label in source installer;do
    for what in fd extended; do cmp "$out/incident/$label-$what.log" "$out/stored/incident/$label-$what.log";done
done
diff -qr "$out/mixed" "$out/stored/mixed"
diff -qr "$out/result/tl70" "$out/stored/tl70"
diff -qr "$out/result/tl72" "$out/stored/tl72"
cmp "$out/result/METHODS.tsv" METHODS.tsv
cmp <(cut -f1-5 METHODS.tsv) <(cut -f1-5 "$out/stored/METHODS70.tsv")
unzip -q AX101-TL66-FULL-REVIEW-TL67-TL70.zip -d "$out/task"
python3 -IB Rebuild/audit.py "$out/result/source" "$out/task/evidence" "$out/result/tl70/map" "$out/stored/sample" "$out/audit"
for tsv in "$out"/audit/*.tsv;do cmp "$tsv" "Audit/${tsv##*/}";done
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
echo FINAL_TL74=PASS
