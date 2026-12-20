#!/bin/bash
# Linux, as an ordinary user. Preserve the supplied tests, including their input.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
test "$(id -u)" != 0 && test "$(uname -s)" = Linux
k=$(realpath "$1")
out=$(realpath -m "$2")
mkdir -m 700 "$out"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
(cd "$k"; sha256sum --quiet -c SHA256SUMS)
unzip -q "$k/AX101-TL72-DHCP-SYSTEMS.zip" -d "$tmp/task"
(cd "$tmp/task"; sha256sum -c SHA256SUMS.txt) >"$out/task.log"
test "$(wc -l <"$out/task.log")" = 126
unzip -q "$k/Sources.zip" -d "$tmp/src"
unzip -q "$k/AX101-RUN217-RC5-TL74-Installer.zip" -d "$tmp/pkg"
x="$tmp/src/ax101-run217"
payload="$tmp/pkg/AX101-RUN217-Installer/app"
test "$(find "$payload" -type f |wc -l)" = 12
for file in "$payload"/*;do cmp "$x/app/$(basename "$file")" "$file";done
echo APP_IDENTICAL
python3 -IB "$k/Rebuild/oi_test.py" >"$out/oi-parser.log"
grep "^LAB_PARSER=PASS" "$out/oi-parser.log"
probe() (
    set -eu
    dst="$out/$1-$2"
    mkdir "$dst" "$tmp/$1-$2"
    export TMPDIR="$tmp/$1-$2"
    python3 -IB "$tmp/task/tests/$2.py" "$3" >"$dst/console.log" 2>&1 || { cat "$dst/console.log";exit 1; }
    while read -r dir; do
        test "$(dirname "$dir")" = "$TMPDIR"
        cp "$dir"/*.jsonl "$dst/"
    done < <(awk '/^evidence / {print $2}' "$dst/console.log")
    grep -q '^candidate ' "$dst/console.log"
    echo "$1 $2 $(grep '^candidate ' "$dst/console.log")"
)
for copy in source installer; do
    app="$x/app"
    if test "$copy" = installer; then app="$payload";fi
    probe "$copy" suite "$app" & a=$!
    probe "$copy" systems "$app" & b=$!
    wait "$a" && wait "$b" || exit 1
    test -f "$x/tests/systems74.py"
    bash "$k/Rebuild/lock.sh" "$app" "$x/tests" >"$out/$copy-fd.log" 2>&1 || { tail -18 "$out/$copy-fd.log";exit 1; }
    grep "^LOCK74=PASS" "$out/$copy-fd.log"
    python3 -IB "$x/tests/systems74.py" "$app" "$tmp/task" >"$out/$copy-extended.log" 2>&1 || { tail -18 "$out/$copy-extended.log";exit 1; }
    grep '^SYSTEMS74=PASS' "$out/$copy-extended.log"
done
for group in suite systems; do
    for f in "$out"/source-"$group"/*.jsonl;do cmp "$f" "$out/installer-$group/$(basename "$f")";done
done
echo TL74_INCIDENT=PASS
