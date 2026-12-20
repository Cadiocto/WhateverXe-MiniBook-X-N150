#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
test "$(id -u)" != 0 && test "$(uname -s)" = Linux || exit 2
kit=$(realpath "${1:?kit}")
out=$(realpath -m "${2:?new output directory}")
mkdir -m 700 "$out"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
(cd "$kit" && sha256sum --quiet -c SHA256SUMS)
unzip -q "$kit/AX101-TL72-DHCP-SYSTEMS.zip" -d task
(cd task && sha256sum --quiet -c SHA256SUMS.txt)
unzip -q "$kit/Sources.zip" -d src
unzip -q "$kit/Recovery/TL74/AX101-RUN217-RC5-TL74-Installer.zip" -d origin
unzip -q "$kit/AX101-RUN217-RC5-TL76-Installer.zip" -d new
cp -a src before
(cd before && git apply -R --whitespace=nowarn "$kit/TL76-from-TL74.diff")
for f in ax101-report ax101-wifi-priv ax101.xml monitor; do cmp "before/ax101-run217/app/$f" "src/ax101-run217/app/$f"; done
test "$(find origin/AX101-RUN217-Installer/app -type f |wc -l)" = 12
for f in origin/AX101-RUN217-Installer/app/*; do cmp "$f" "before/ax101-run217/app/${f##*/}"; done
diff -qr before/ax101-run217/driver src/ax101-run217/driver
diff -qr before/ax101-run217/ci src/ax101-run217/ci
(cd before && git apply --whitespace=nowarn "$kit/TL76-from-TL74.diff")
diff -qr src before
x="$tmp/src/ax101-run217"
v="$x/review/tl76"
for file in incident.sh mixed.sh reviewer.sh suite76.sh;do cmp "$v/$file" "$kit/Rebuild/$file";done
run_set() (
    set -eu
    label=$1
    app=$(realpath "$2")
    expect=$3
    python3 -IB "$v/scenarios.py" "$app" "$tmp/task" >"$out/$label.jsonl"
    python3 -IB "$v/score.py" "$expect" "$out/$label.jsonl" | tee "$out/$label-score.log"
    python3 -IB "$x/tests/observe76.py" "$app" "$tmp/task" >"$out/$label-boundary.log"
    if test "$expect" = candidate; then
        grep -Fx 'BOUNDARY76=PASS 73' "$out/$label-boundary.log"
        grep '^EXPORTED76=PASS' "$out/$label-boundary.log"
    else
        grep -Fx 'PREVIOUS_DAD=REPRODUCED 2' "$out/$label-boundary.log"
    fi
)
run_set old origin/AX101-RUN217-Installer/app baseline & a=$!
run_set installer new/AX101-RUN217-Installer/app candidate & b=$!
run_set source "$x/app" candidate & c=$!
wait "$a" && wait "$b" && wait "$c" || exit 1
cmp "$out/installer.jsonl" "$out/source.jsonl"
cmp "$out/installer-boundary.log" "$out/source-boundary.log"
echo TL76_REPLAY=PASS
