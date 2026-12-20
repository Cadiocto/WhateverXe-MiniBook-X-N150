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
unzip -q "$kit/AX101-RUN217-RC5-TL57-TEAMLEAD-REVIEW-HOLD.zip" -d tl
(cd tl;sha256sum --quiet -c SHA256SUMS)
cmp tl/reference/AX101-RUN217-RC5-TL56-TL57-AGENT.zip "$kit/AX101-RUN217-RC5-TL56-TL57-AGENT.zip"
unzip -q "$kit/Sources.zip" -d src
installer="$kit/AX101-RUN217-RC5-TL74-Installer.zip"
unzip -q "$installer"
x="$d/src/ax101-run217"
app="$d/AX101-RUN217-Installer/app"
for f in tl/0*.md tl/SHA256SUMS tl/check.py tl/verify_original.py tl/tests/*;do
    cmp "$f" "$x/review/TL58-60/${f#tl/}"
done
for f in "$app"/*;do cmp "$f" "$x/app/${f##*/}";done
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$kit/TL74-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60.diff")
p="$d/held/ax101-run217"
for f in tl/baseline-1.4.13/*;do cmp "$f" "$p/app/${f##*/}";done
diff -qr "$p/driver" "$x/driver"
diff -qr "$p/ci" "$x/ci"
cmp src/.github/workflows/ax101-run217.yml held/.github/workflows/ax101-run217.yml
echo TL60_SOURCE_PAIR=PASS
python3 -IB tl/check.py --history --out "$out/history"
rc=0
python3 -IB tl/check.py --app "$p/app" --out "$out/red" >"$out/red.log" || rc=$?
test "$rc" = 1
cmp "$out/history/1.4.13-journey.log" "$out/red/source-journey.log"
grep -qx HOLD "$out/red.log"
test "$(grep 'client_unknown' "$out/red/source-journey.log"|grep -c '"result": "FAIL"')" = 10
echo TL60_RED=PASS
python3 -IB tl/check.py --app "$x/app" --installer "$installer" --out "$out/strict"
cp -a src before
(cd before;git apply -R --whitespace=nowarn "$kit/TL74-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60-review.diff")
rc=0
python3 -IB "$x/tests/self60.py" "$d/before/ax101-run217/app" >"$out/review-red.log" 2>&1 || rc=$?
test "$rc" = 1
grep -qx 'FAILED (failures=18)' "$out/review-red.log"
test "$(grep '^FAIL: test_' "$out/review-red.log"|cut -d' ' -f2|sort -u|wc -l)" = 4
echo TL60_REVIEW_RED=PASS
cp -a src earlier
(cd earlier;git apply -R --whitespace=nowarn "$kit/TL74-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60-options.diff")
rc=0
python3 -IB "$x/tests/options60.py" "$d/earlier/ax101-run217/app" >"$out/options-red.log" 2>&1 || rc=$?
test "$rc" = 1
grep -qx 'FAILED (failures=7)' "$out/options-red.log"
test "$(grep '^FAIL: test_' "$out/options-red.log"|cut -d' ' -f2|sort -u|wc -l)" = 4
echo TL60_OPTIONS_RED=PASS
for origin in source installer;do
    if [ "$origin" = source ];then target="$x/app";else target="$app";fi
    for suite in paths60 self60 options60 process60 races60 journey60;do
        echo "TL60_RUN $origin $suite"
        timeout 110 python3 -IB "$x/tests/$suite.py" "$target"
    done
done
echo TL60_REPLAY=PASS
