#!/bin/bash
# Paired source/installer replay. No privileged operations or real network access.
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
unzip -q "$k/AX101-TL66-FULL-REVIEW-TL67-TL70.zip" -d tl
(cd tl; sha256sum --quiet -c SHA256SUMS; python3 -IB tests/check_reference.py)
unzip -q "$k/Sources.zip" -d src
unzip -q "$k/AX101-RUN217-RC5-TL76-Installer.zip" -d pkg
for t in 42 62 64 66; do unzip -q "$k"/Recovery/TL$t/*Installer.zip -d "prior$t"; done
x="$d/src/ax101-run217"
cp -a src held
(cd held;git apply -R --whitespace=nowarn "$k/TL76-from-TL70.diff"
git apply -R --whitespace=nowarn "$k/TL70.diff")
cp -a held again
(cd again;git apply --whitespace=nowarn "$k/TL70.diff"
git apply --whitespace=nowarn "$k/TL76-from-TL70.diff")
diff -qr src again
diff -qr src/ax101-run217/driver held/ax101-run217/driver
diff -qr src/ax101-run217/ci held/ax101-run217/ci
diff -qr src/.github held/.github
for f in ax101-report ax101-wifi-priv monitor ax101.xml tray;do cmp "$x/app/$f" "held/ax101-run217/app/$f";done
diff -qr held/ax101-run217/app tl/reference/TL66/app
for f in $(cd tl/reference/TL66;find . -type f);do cmp "tl/reference/TL66/$f" "held/ax101-run217/$f";done
for f in pkg/AX101-RUN217-Installer/app/*;do cmp "$f" "$x/app/${f##*/}";done
for f in prior66/AX101-RUN217-Installer/app/*;do cmp "$f" "held/ax101-run217/app/${f##*/}";done
cmp prior66/AX101-RUN217-Installer/iwx pkg/AX101-RUN217-Installer/iwx
echo TL70_DIFF_PAYLOAD=PASS
python3 -IB tl/tests/parser.py prior{42,62,64,66}/AX101-RUN217-Installer/app >"$o/versions.txt"
cmp "$o/versions.txt" tl/evidence/versions.txt
python3 -IB tl/tests/trace_map.py "$x" "$o/map"
python3 -IB tl/tests/trace_map.py held/ax101-run217 prior-map
diff -qr prior-map tl/evidence/map
python3 -IB "$x/diagnostics/analysis_test.py"
for t in source installer;do
    old="$d/held/ax101-run217/app"
    app="$x/app"
    if test "$t" = installer; then
        old="$d/prior66/AX101-RUN217-Installer/app"
        app="$d/pkg/AX101-RUN217-Installer/app"
    fi
    for v in red green;do
        target="$app"
        want=0
        if test "$v" = red;then target="$old";want=1;fi
        for name in replay rejoin candidate os_contract;do
            args=()
            case "$name" in
                replay) suffix=;args=(tl/reference/TL66/tests);;
                rejoin) suffix=-rejoin;args=(tl/reference/TL66/tests);;
                candidate) suffix=-candidate;;
                os_contract) suffix=-snapshot;want=0;;
            esac
            f="$t$suffix.jsonl"
            rc=0
            python3 -IB "tl/tests/$name.py" "${args[@]}" "$target" >"$o/$v-$f" || rc=$?
            test "$rc" = "$want"
            if test "$v" = red;then cmp "$o/$v-$f" "tl/evidence/$f";fi
        done
    done
    python3 -IB tl/tests/readback.py tl/reference/TL66/tests "$old" prior42/AX101-RUN217-Installer/app >"$o/$t-readback.txt"
    cmp "$o/$t-readback.txt" "tl/evidence/$t-readback.txt"
    for a in old new;do
        entry="$app"
        if test "$a" = old;then entry="$old";fi
        python3 -IB "$x/tests/cross70.py" "$entry" "$a" "$d/$t-$a" >>"$o/$t-cross.jsonl"
        python3 -IB "$x/tests/cross70.py" "$app" second "$d/$t-$a" >>"$o/$t-cross.jsonl"
    done
    python3 -IB "$x/tests/cross70.py" "$app" matrix "$d" >>"$o/$t-cross.jsonl"
    python3 -IB "$x/tests/boundaries70.py" "$app" >"$o/$t-boundaries.jsonl"
    python3 -IB - "$o" "$t" <<'PY'
from pathlib import Path
import sys,json
out,t=sys.argv[1:]
def rows(tag):return list(map(json.loads,(Path(out)/tag).read_text().splitlines()))
for tag,n,p in [('',61,38),('-rejoin',60,28)]:
    for stage,passed in (('green',n),('red',p)):
        r=rows(stage+'-'+t+tag+'.jsonl')[-1]
        assert (r['total'],r['failed'],r['passed'])==(n,n-passed,passed)
for stage in ('green','red'):
    assert rows(stage+'-'+t+'-candidate.jsonl')[-1]['candidate_is_not_a_sample']==(stage=='green')
r=rows(t+'-cross.jsonl')
assert len(r)==22 and sum(x['case']=='walk' for x in r)==12
assert sum(x['case']=='boot-B' and x['screen']=='ready' for x in r)==2
assert rows(t+'-boundaries.jsonl')[-1]['passed']==29
print('TL70',t,'A 61/61 B 60/60 candidate PASS cross 22 PASS')
PY
done
for f in green-source{,-rejoin,-candidate,-snapshot}.jsonl source-{cross,boundaries}.jsonl;do cmp "$o/$f" "$o/${f/source/installer}";done
echo TL70_REPLAY=PASS
