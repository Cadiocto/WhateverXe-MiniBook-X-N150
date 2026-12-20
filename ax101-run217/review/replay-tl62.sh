#!/bin/bash
# Linux, as an ordinary user. All device and system calls under test are simulated.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
unset PYTHONOPTIMIZE PYTHONPATH
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
kit=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "${1:?pass a fresh log directory}")
case "$out/" in "$kit/"*) exit 2;; esac
mkdir -m 700 "$out"
(cd "$kit";sha256sum --quiet -c SHA256SUMS)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
cd "$d"
unzip -q "$kit/AX101-RUN217-RC5-TL60-TEAMLEAD-REVIEW-HOLD.zip" -d tl
(cd tl;sha256sum --quiet -c SHA256SUMS)
cmp tl/reference/AX101-RUN217-RC5-TL57-TEAMLEAD-REVIEW-HOLD.zip "$kit/AX101-RUN217-RC5-TL57-TEAMLEAD-REVIEW-HOLD.zip"
unzip -q "$kit/Sources.zip" -d src
installer="$kit/AX101-RUN217-RC5-TL76-Installer.zip"
unzip -q "$installer"
x="$d/src/ax101-run217"
app="$d/AX101-RUN217-Installer/app"
for f in tl/0*.md tl/SHA256SUMS tl/PROMPT.txt tl/check.py tl/tests/*;do
    cmp "$f" "$x/review/TL61-62/${f#tl/}"
done
for f in "$app"/*;do cmp "$f" "$x/app/${f##*/}";done
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff")
p="$d/held/ax101-run217"
for f in tl/baseline-1.4.14/*;do cmp "$f" "$p/app/${f##*/}";done
diff -qr "$p/driver" "$x/driver"
diff -qr "$p/ci" "$x/ci"
cmp src/.github/workflows/ax101-run217.yml held/.github/workflows/ax101-run217.yml
echo TL62_SOURCE_PAIR=PASS
python3 -IB tl/check.py --history --out "$out/history"
rc=0
python3 -IB tl/check.py --app "$p/app" --out "$out/red" >"$out/red.log" || rc=$?
test "$rc" = 1
cmp "$out/history/1.4.14-transitions.log" "$out/red/source-transitions.log"
grep -qx HOLD "$out/red.log"
test "$(grep 'client_unknown' "$out/red/source-transitions.log"|grep -c '"result": "FAIL"')" = 12
echo TL62_RED=PASS
for pair in paths62=7 route62=2 self62=10 late62=7;do
    rc=0
    file="$out/${pair%=*}-red.log"
    python3 -IB "$x/tests/${pair%=*}.py" "$p/app" >"$file" 2>&1 || rc=$?
    test "$rc" = 1
    grep -qx "FAILED (failures=${pair#*=})" "$file"
done
cp -a src early62
(cd early62; git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62-late.diff")
rc=0
python3 -IB "$x/tests/late62.py" "$d/early62/ax101-run217/app" >"$out/late62-early.log" 2>&1 || rc=$?
test "$rc" = 1
grep -qx 'FAILED (failures=7)' "$out/late62-early.log"
echo TL62_REVIEW_RED=PASS
python3 -IB tl/check.py --app "$x/app" --installer "$installer" --out "$out/strict"
cmp "$out/strict/source-transitions.log" "$out/strict/installer-transitions.log"
for origin in source installer;do
    if [ "$origin" = source ];then target="$x/app";else target="$app";fi
    for suite in paths62 route62 self62 late62 process62 races62 traffic62;do
        echo "TL62_RUN $origin $suite"
        timeout 180 python3 -IB "$kit/loopback-only.py" "$x/tests/$suite.py" "$target"
    done
    python3 -IB "$x/tests/paths62.py" "$target" --matrix
done
echo TL62_REPLAY=PASS
