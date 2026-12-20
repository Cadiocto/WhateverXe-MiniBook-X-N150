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
unzip -q "$kit/AX101-TL63-TL64-AGENT-RU.zip" -d tl
(cd tl;sha256sum --quiet -c SHA256SUMS)
unzip -q "$kit/Sources.zip" -d src
unzip -q "$kit/AX101-RUN217-RC5-TL76-Installer.zip" -d new
unzip -q "$kit/Recovery/TL62/AX101-RUN217-RC5-TL62-Installer.zip" -d old
unzip -q "$kit/Recovery/TL42/AX101-RUN217-Installer.zip" -d parent
x="$d/src/ax101-run217"
diff -qr tl "$x/review/TL63-64"
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64.diff")
# The installer updates the 12 files of SCOPE. Four existing service
# wrappers are unchanged and must be compared separately.
for f in old/AX101-RUN217-Installer/app/*;do
    cmp "$f" "held/ax101-run217/app/${f##*/}"
done
for f in ax101-report ax101-wifi-priv ax101.xml monitor;do
    cmp "held/ax101-run217/app/$f" "$x/app/$f"
done
diff -qr held/ax101-run217/driver "$x/driver"
diff -qr held/ax101-run217/ci "$x/ci"
cmp held/.github/workflows/ax101-run217.yml src/.github/workflows/ax101-run217.yml
cmp old/AX101-RUN217-Installer/iwx new/AX101-RUN217-Installer/iwx
for f in new/AX101-RUN217-Installer/app/*;do
    cmp "$f" "$x/app/${f##*/}"
done
test "$(find "$x/app" -type f |wc -l)" = 16
test "$(find new/AX101-RUN217-Installer/app -type f |wc -l)" = 12
unzip -q "$kit/illumos-tl64.zip" -d gate
(cd gate;tail -n+2 "$x/evidence/tl64-illumos.txt"|head -3|while read -r hash oid file; do
    echo "$hash  $file"|sha256sum --quiet -c -
    test "$(git hash-object "$file")" = "$oid"
done)
for pair in source=held/ax101-run217/app installer=old/AX101-RUN217-Installer/app tl42=parent/AX101-RUN217-Installer/app; do
    name="${pair%=*}"
    rc=0
    python3 -IB tl/tests/cold.py "${pair#*=}" >"$out/$name.red" || rc=$?
    test "$rc" = 1
    cmp "$out/$name.red" "tl/evidence/$name.log"
    echo "RED64 $name MATCH"
done
cp -a src before
(cd before;git apply -R --whitespace=nowarn "$kit/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL70.diff"
git apply -R --whitespace=nowarn "$kit/TL66.diff"
git apply -R --whitespace=nowarn "$kit/TL64-audit.diff")
rc=0
python3 -IB "$x/tests/races64.py" "$d/before/ax101-run217/app" >"$out/audit.red" || rc=$?
test "$rc" = 1
cmp "$out/audit.red" "$x/evidence/tl64-audit-red.txt"
echo RACE64_RED=22
for origin in source installer;do
    if [ "$origin" = source ];then target="$x/app";else target="$d/new/AX101-RUN217-Installer/app";fi
    python3 -IB tl/tests/cold.py "$target" >"$out/$origin.log"
    grep -Fx '{"assertions": 20, "failed": []}' "$out/$origin.log"
    test "$(grep -c '"power_failed": 1,' "$out/$origin.log")" = 10
    echo "COLD64 $origin 20/20"
    python3 -IB "$x/tests/boot64.py" "$target" tests
    for extra in races64 process64 series64 boot64; do
        python3 -IB "$x/tests/$extra.py" "$target" |tee "$out/$origin-$extra.log"
    done
done
cmp "$out/source.log" "$out/installer.log"
echo TL64_REPLAY=PASS
