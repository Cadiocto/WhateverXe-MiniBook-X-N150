#!/bin/bash
# Paired source / installer with three exact checks against the rejected baseline.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH
test "$(id -u)" != 0 && test "$(uname -s)" = Linux
k=$(cd "$(dirname "$0")" && pwd)
o=$(realpath -m "${1:?new result directory}")
case "$o/" in "$k/"*) exit 2;; esac
mkdir -m 700 "$o"
(cd "$k" && sha256sum --quiet -c SHA256SUMS)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
cd "$d"
unzip -q "$k/AX101-TL70-HOLD-TL71-TL72.zip" -d tl
(cd tl; sha256sum --quiet -c SHA256SUMS)
unzip -q "$k/Sources.zip" -d src
unzip -q "$k/AX101-RUN217-RC5-TL74-Installer.zip" -d pkg
unzip -q "$k"/Recovery/TL70/*Installer.zip -d prior
x="$d/src/ax101-run217"
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$k/TL74-from-TL70.diff")
cp -a held again
(cd again;git apply --whitespace=nowarn "$k/TL74-from-TL70.diff")
diff -qr src again
for dir in .github ax101-run217/driver ax101-run217/ci;do diff -qr "src/$dir" "held/$dir";done
for f in ax101-report ax101-wifi-priv monitor ax101.xml tray;do cmp "$x/app/$f" "held/ax101-run217/app/$f";done
for f in tl/reference/TL70/*.py;do
    cmp "$f" "held/ax101-run217/app/${f##*/}"
    cmp "$f" "prior/AX101-RUN217-Installer/app/${f##*/}"
done
cmp prior/AX101-RUN217-Installer/iwx pkg/AX101-RUN217-Installer/iwx
for f in pkg/AX101-RUN217-Installer/app/*;do cmp "$f" "$x/app/${f##*/}";done
for t in reference source payload;do
    case "$t" in
      reference) app=tl/reference/TL70;;
      source) app=held/ax101-run217/app;;
      payload) app=prior/AX101-RUN217-Installer/app;;
    esac
    rc=0
    python3 -IB tl/tests/transitions.py "$app" >"$o/red-$t.jsonl" || rc=$?
    test "$rc" = 1
    cmp "$o/red-$t.jsonl" "tl/evidence/$t.jsonl"
done
test "$(tail -1 "$o/red-source.jsonl")" = '{"failed":40,"passed":56,"total":96}'
echo TL70_RED=PASS 56/96
for t in source installer;do
    app="$x/app"
    if test "$t" = installer; then app="$d/pkg/AX101-RUN217-Installer/app";fi
    python3 -IB tl/tests/transitions.py "$app" >"$o/green-$t.jsonl"
    test "$(tail -1 "$o/green-$t.jsonl")" = '{"failed":0,"passed":96,"total":96}'
    python3 -IB "$x/tests/edges72.py" "$app" >"$o/edges-$t.jsonl"
done
cmp "$o/green-source.jsonl" "$o/green-installer.jsonl"
cmp "$o/edges-source.jsonl" "$o/edges-installer.jsonl"
python3 -IB - "$o" <<'PY'
import json,sys
from pathlib import Path
def records(name):
    rows=list(map(json.loads,(Path(sys.argv[1])/(name+'-source.jsonl')).read_text().splitlines()))
    assert rows[-1]['total']==len(rows)-1
    return rows[:-1]
red,green=records('red'),records('green')
for a,b in zip(red,green,strict=True):
    assert all(a[k]==b[k] for k in ('group','mode','src','dst','form','phase'))
    assert b['ready'] and b['ok'] and b['retry_ready'] is None
assert sum(not a['ok'] and a['group']=='TL71' for a in red)==22
assert sum(not a['ok'] and a['group']=='TL72' for a in red)==18
edges=records('edges')
assert len({r['case'] for r in edges})==len(edges)==64 and all(r['passed'] for r in edges)
print('TL72_GREEN=PASS 96/96 source installer')
print('EDGES72=PASS',len(edges))
PY
echo TL72_REPLAY=PASS
