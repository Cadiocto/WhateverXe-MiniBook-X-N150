#!/bin/bash
# Keep the pinned inputs, test outputs, and final verification separate.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
test "$(id -u)" != 0
tools=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "${1:?prepared workspace}")
docs=$(realpath "${2:?review documents}")
history=$(realpath "${3:?reviewed history directory}")
dst=$(realpath -m "${4:?new destination}")
r="$w/result"
mkdir -m 700 "$dst"
cd "$dst"
grep -Fx ALL_REPLAYS_TL72=PASS "$w.complete.log"
grep -Fx 'MIGRATION72=PASS TL62 -> TL42 -> TL72 -> TL42 D1 True' "$r/package.log"
grep -Fx 'MIGRATION72=PASS TL62 -> TL42 -> TL72 -> TL42 D1 False' "$r/package.log"
for d in True False;do
    grep -Fx "MIGRATION72=PASS TL66 -> TL42 -> TL72 -> TL42 D1 $d" "$r/package.log"
done
(cd "$w/kit" && python3 -IB verify-rc5.py)
python3 -IB "$w/kit/validate-rc5.py" "$r" | cmp - "$r/validation.log"
python3 -IB "$w/kit/methods.py" "$r" | cmp - "$r/METHODS.tsv"
cut -f1-5 "$w/old/METHODS.tsv" > previous.tsv
cat "$r/METHODS.tsv" | cut -f1-5 | cmp - previous.tsv
python3 -IB "$w/kit/matrix.py" "$r" matrix-check
diff -qr matrix-check "$r/Matrix"
cp -a "$w/kit" kit
cp -a "$w/evidence" logs
cp -a "$r"/{*.log,tl57,tl60,tl62,tl64,tl66,tl70,tl72} logs/
cp "$w.complete.log" logs/complete.log
cp "$w.prepare.log" logs/packaging.log
cp -a "$history"/. logs/
cp -a "$w/old/METHODS.tsv" logs/METHODS70.tsv
for app in source installer;do
    for i in 1 2 3;do
        cmp "logs/tl66/$app-$i.log" logs/tl66/source-1.log
    done
done
bash "$tools/mixed.sh" kit logs/mixed
cp -a "$r"/{METHODS.tsv,Matrix} kit/
cp -a "$docs"/. kit/
python3 -IB "$tools/audit.py" "$w/src" "$w/previous/evidence" logs/tl70/map logs/sample reproduced
for tsv in reproduced/*.tsv;do cmp "$tsv" "kit/Audit/${tsv##*/}";done
mkdir kit/Rebuild
cp "$tools"/{README.md,*.sh,*.py} kit/Rebuild/
cp "$tools/pack-handoff.py" kit/
python3 -IB "$tools/pack-handoff.py" logs kit/Logs.zip
python3 -IB "$tools/pack-handoff.py" "$r/shots" kit/Screenshots.zip
bash "$tools/manifest.sh" kit
name=AX101-RUN217-RC5-TL72-TEAMLEAD-HANDOFF.zip
python3 -IB "$tools/pack-handoff.py" kit "$name"
sha256sum "$name" | tee before.sha256
