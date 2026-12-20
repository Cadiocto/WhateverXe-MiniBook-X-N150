#!/bin/bash
# Linux, as an ordinary user. All module and device calls are simulated.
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
unzip -q "$kit/AX101-RUN217-RC5-TL56-TL57-AGENT.zip" -d tl
(cd tl;sha256sum --quiet -c SHA256SUMS)
hold=AX101-RUN217-RC5-TL55-TEAMLEAD-REVIEW-HOLD.zip
cmp "tl/reference/$hold" "$kit/$hold"
unzip -q "$kit/$hold" -d hold
(cd hold;sha256sum --quiet -c SHA256SUMS)
unzip -q "$kit/Sources.zip" -d src
installer="$kit/AX101-RUN217-RC5-TL76-Installer.zip"
unzip -q "$installer"
x="$d/src/ax101-run217"
app="$d/AX101-RUN217-Installer/app"
for f in tl/0*.md tl/SHA256SUMS tl/check*.py tl/tools/*;do
    cmp "$f" "$x/review/TL56-57/${f#tl/}"
done
for f in hold/tests/* hold/run_review.py;do cmp "$f" "$x/review/TL56-57/${f#hold/}";done
for f in "$app"/*;do cmp "$f" "$x/app/${f##*/}";done
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60.diff"
 git apply -R --whitespace=nowarn "$kit/TL57.diff")
p="$d/held/ax101-run217"
for f in hold/baseline-1.4.12/*;do cmp "$f" "$p/app/${f##*/}";done
diff -qr "$p/driver" "$x/driver"
diff -qr "$p/ci" "$x/ci"
cmp "$p/driver/source.json" tl/reference/iwx/source.json
cmp src/.github/workflows/ax101-run217.yml held/.github/workflows/ax101-run217.yml
echo TL57_SOURCE_PAIR=PASS
python3 -IB tl/check.py --baseline --out "$out/history"
python3 -IB tl/check_return.py --baseline --out "$out/return-history"
if python3 -IB tl/check.py --app "$p/app" --out "$out/red" >"$out/red.log";then exit 1;else test $? -eq 1;fi
grep '^CANDIDATE=HOLD' "$out/red.log"
if python3 -IB tl/check_return.py --app "$p/app" --out "$out/red-return" >"$out/red-return.log";then exit 1;else test $? -eq 1;fi
grep '^RETURN_CASES=HOLD' "$out/red-return.log"
python3 -IB tl/check.py --app "$x/app" --installer "$installer" --out "$out/strict"
python3 -IB tl/check_return.py --app "$x/app" --installer "$installer" --out "$out/return"
python3 -IB tl/check_layout.py --app "$x/app"
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 python3 -IB "$x/tests/driver57.py" tl/reference/iwx "$kit/Controls/if_iwxreg.h"
cp -a src early
(cd early;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60.diff"
 git apply -R --whitespace=nowarn "$kit/TL57-edges.diff")
if python3 -IB early/ax101-run217/tests/tl57_paths.py "$d/early/ax101-run217/app" >"$out/edges-red.log" 2>&1;then exit 1;else test $? -eq 1;fi
grep -qx 'FAILED (failures=5)' "$out/edges-red.log"
echo TL57_ADDITIONAL_RED=PASS
cp -a src original
(cd original;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff"
git apply -R --whitespace=nowarn "$kit/TL62.diff"
 git apply -R --whitespace=nowarn "$kit/TL60.diff"
 git apply -R --whitespace=nowarn "$kit/TL57-review.diff")
if python3 -IB "$x/tests/self57.py" "$d/original/ax101-run217/app" >"$out/review-red.log" 2>&1;then exit 1;else test $? -eq 1;fi
grep -qx 'FAILED (failures=5)' "$out/review-red.log"
if python3 -IB "$x/tests/process57.py" "$d/early/ax101-run217/app" >"$out/kill-red.log" 2>&1;then exit 1;else test $? -eq 1;fi
grep -qx 'AssertionError: post_wpa' "$out/kill-red.log"
echo TL57_SELF_RED=PASS
python3 -IB "$x/tests/install57.py" "$kit"
for origin in source installer;do
    if [ "$origin" = source ];then target="$x/app";else target="$app";fi
    for i in {1..5};do
        log="$out/worker-$origin-$i.log"
        timeout 40 python3 -IB hold/tests/replay.py "$target" --worker-only >"$log"
        grep -q '^COUNTS {"total": 2, "fail": \[\], "error": \[\], "skipped": 0}' "$log"
        echo TL57_WORKERS=PASS "$origin" "$i"
    done
    timeout 90 python3 -IB "$x/tests/tl57_paths.py" "$target"
    timeout 60 python3 -IB "$x/tests/self57.py" "$target"
    timeout 60 python3 -IB "$x/tests/journey57.py" "$target"
    timeout 60 python3 -IB "$x/tests/process57.py" "$target"
done
for f in "$app"/*;do cat "$f" >"$x/app/${f##*/}";done
/usr/bin/python3 -B "$kit/loopback-only.py" "$x/tests/test_tl57.py"
echo TL57_REPLAY=PASS
