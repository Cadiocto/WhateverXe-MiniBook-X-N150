#!/bin/bash
# Linux, as an ordinary user. No live APs or OS network configuration.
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
unzip -q "$kit/AX101-TL64-HOLD-TL65-TL66.zip" -d tl
(cd tl;sha256sum --quiet -c SHA256SUMS)
unzip -q "$kit/Sources.zip" -d src
unzip -q "$kit/AX101-RUN217-RC5-TL76-Installer.zip" -d new
unzip -q "$kit/Recovery/TL64/AX101-RUN217-RC5-TL64-Installer.zip" -d old
unzip -q "$kit/illumos-tl66.zip" -d gate
x="$d/src/ax101-run217"
for f in tl/*md tl/tests/* tl/evidence/* tl/PROMPT.txt tl/SHA256SUMS; do
    cmp "$f" "$x/review/TL65-66/${f#tl/}"
done
(cd gate;sed -n '2,7p' "$x/evidence/tl66-illumos.txt" |while read -r hash oid file; do
    echo "$hash  $file"|sha256sum --quiet -c -
    test "$(git hash-object "$file")" = "$oid"
done)
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff")
diff -qr tl/reference/source held/ax101-run217/app
diff -qr tl/reference/installer old/AX101-RUN217-Installer/app
for f in $(cd tl/reference/ax101-run217;find . -type f); do
    cmp "tl/reference/ax101-run217/$f" "held/ax101-run217/$f"
done
diff -qr held/ax101-run217/driver "$x/driver"
diff -qr held/ax101-run217/ci "$x/ci"
cmp held/.github/workflows/ax101-run217.yml src/.github/workflows/ax101-run217.yml
cmp old/AX101-RUN217-Installer/iwx new/AX101-RUN217-Installer/iwx
for f in new/AX101-RUN217-Installer/app/*;do
    cmp "$f" "$x/app/${f##*/}"
done
for f in ax101-report ax101-wifi-priv ax101.xml monitor;do
    cmp "held/ax101-run217/app/$f" "$x/app/$f"
done
for origin in source installer;do
    rc=0
    python3 -IB tl/tests/replay.py "tl/reference/$origin" >"$out/$origin.red" || rc=$?
    test "$rc" = 1
    cmp "$out/$origin.red" "tl/evidence/$origin.log"
    grep -Fx 'TOTAL 88 PASS 52 FAIL 36' "$out/$origin.red"
    echo "RED66 $origin MATCH"
done
# New cases must fail on the actual frozen code before its corresponding fix.
for stage in timing policy;do
    cp -a src "$stage"
    (cd "$stage";git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66-$stage.diff")
    if test "$stage" = timing;then
        suite=timing66
        n=7
    else
        suite=extra66
        n=5
    fi
    rc=0
    if test "$stage" = policy;then script="$d/$stage/ax101-run217/tests/extra66.py";else script="$x/tests/$suite.py";fi
    python3 -IB "$script" "$d/$stage/ax101-run217/app" >"$out/$stage.red" 2>&1 || rc=$?
    test "$rc" = 1
    grep -Fx "FAILED (failures=$n)" "$out/$stage.red"
    grep '^FAIL:' "$out/$stage.red" |cmp - "$x/evidence/tl66-$stage-red.txt"
    echo "AUDIT66 $stage $n MATCH"
done
for origin in source installer;do
    if [ "$origin" = source ];then target="$x/app";else target="$d/new/AX101-RUN217-Installer/app";fi
    for attempt in 1 2 3;do
        log="$out/$origin-$attempt.log"
        python3 -IB tl/tests/replay.py "$target" >"$log"
        grep -Fx 'COLD 78 PASS 78 FAIL 0' "$log"
        grep -Fx 'AP_LOSS 10 PASS 10 FAIL 0' "$log"
        grep -Fx 'TOTAL 88 PASS 88 FAIL 0' "$log"
        cmp "$out/source-1.log" "$log"
        echo "TL66 $origin $attempt 88/88"
    done
    for suite in boot66 timing66 extra66 process66;do
        python3 -IB "$x/tests/$suite.py" "$target" 2>&1|tee "$out/$origin-$suite.log"
    done
done
echo TL66_REPLAY=PASS
