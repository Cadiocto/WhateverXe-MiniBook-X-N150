#!/bin/bash
# Paired reviewer controls and a lower-level comparison with the frozen source.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
test "$(id -u)" != 0
kit=$(realpath "$1")
out=$(realpath -m "$2")
mkdir -m 700 "$out"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
unzip -q "$kit/Sources.zip" -d src
unzip -q "$kit/AX101-TL72-DHCP-SYSTEMS.zip" -d task
unzip -q "$kit/AX101-RUN217-RC5-TL76-Installer.zip" -d pkg
x="$tmp/src/ax101-run217"
for copy in source installer;do
    app="$x/app"
    if test "$copy" = installer; then app="$tmp/pkg/AX101-RUN217-Installer/app";fi
    python3 -IB "$kit/Review/extra.py" "$app" "$tmp/task" >"$out/$copy.log"
    grep -Fx EXTRA_REVIEW=PASS "$out/$copy.log"
    python3 -IB "$kit/Original/replay.py" "$x" "$app" >"$out/$copy-history.log"
    test "$(grep -c '^HISTORICAL EXPECTATION FAILED' "$out/$copy-history.log")" = 4
done
cmp "$out/source.log" "$out/installer.log"
cmp "$out/source-history.log" "$out/installer-history.log"
cp -a src original
(cd original;git apply -R --whitespace=nowarn "$kit/TL76.diff")
for test in process64.py process66.py; do cmp "original/ax101-run217/tests/$test" "$kit/Original/$test";done
for file in task/reference/TL72/app/*;do cmp "$file" "original/ax101-run217/app/$(basename "$file")";done
diff -qr original/ax101-run217/driver src/ax101-run217/driver
diff -qr original/ax101-run217/ci src/ax101-run217/ci
for f in ax101.xml ax101-wifi-priv ax101-report monitor tray; do cmp "original/ax101-run217/app/$f" "src/ax101-run217/app/$f";done
(cd original;git apply --whitespace=nowarn "$kit/TL76.diff")
diff -qr src original
(cd original;git apply -R --whitespace=nowarn "$kit/TL76-from-c5ac4a4.diff"; git apply --whitespace=nowarn "$kit/TL76-from-c5ac4a4.diff")
diff -qr src original
echo REVIEW_CONTROLS=PASS
