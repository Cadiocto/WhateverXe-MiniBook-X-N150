#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
tools=$(cd "$(dirname "$0")" && pwd)
kit=$(realpath "${1:?kit}")
out=$(realpath -m "${2:?new output directory}")
mkdir -m 700 "$out"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
(cd "$kit" && sha256sum --quiet -c SHA256SUMS)
unzip -q "$kit/Sources.zip" -d "$tmp/src"
unzip -q "$kit/AX101-RUN217-RC5-TL70-Installer.zip" -d "$tmp/pkg"
x="$tmp/src/ax101-run217"
for copy in source installer; do
    app="$x/app"
    if test "$copy" = installer; then app="$tmp/pkg/AX101-RUN217-Installer/app"; fi
    python3 -IB "$tools/wire.py" "$app" "$x/tests" >"$out/$copy-wire.log"
    grep -Fx WIRE70=PASS "$out/$copy-wire.log"
    python3 -IB "$tools/crosscheck.py" "$x/tests" "$app" >"$out/$copy.log"
    grep -Fx 'MIXED66=PASS 24 cold + 8 returns' "$out/$copy.log"
done
cmp "$out/source.log" "$out/installer.log"
cmp "$out/source-wire.log" "$out/installer-wire.log"
