#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Supply the c893 source or its usr/src/{uts,common} headers plus both
# pinned vgatext files and original npe.c. No loader or physical device.
set -euo pipefail
export LC_ALL=C
d=$(dirname "$(realpath "$0")")
c=$(realpath "${1:?c893 source}")
cd "$d"
v=$(realpath ../../tl11/iommu)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
h=usr/src/uts/common/sys/ddi_impldefs.h
test "$(git hash-object "$c/$h")" == 2570fe877226fae9692f90b8190c0c3eb3abf2c5
mkdir -p "$w/overlay/$(dirname "$h")" "$w/retire/generated"
cp "$c/$h" "$w/overlay/$h"
for f in ../../tl06/source/gate.diff ../../tl{09,10,11}/gate.diff "$v"/{gate,view-gate}.diff bar-gate.diff; do
    f=$(realpath "$f")
    (cd "$w/overlay"; git apply --whitespace=error-all --include="$h" "$f")
done
n=usr/src/uts/i86pc/io/pciex/npe.c
test "$(git hash-object "$c/$n")" == 33823b0d0a8799aea52191f3b0a68ab0d73b373a
mkdir -p "$w/overlay/$(dirname "$n")"
cp "$c/$n" "$w/overlay/$n"
for f in ../../tl06/source/gate.diff ../../tl10/gate.diff "$v/gate.diff"; do
    f=$(realpath "$f")
    (cd "$w/overlay"; git apply --whitespace=error-all --include="$n" "$f")
done
u=$c/usr/src/uts
overlay=$w/overlay/usr/src/uts
t=$w/retire
# Reuse the same DDI profile as the console in this checkout.
source <(sed -n '/^f=(-Werror/,/^   .*gfx_private")/p; /^f+=(/,/^   -DNPE_VGATEXT_OWNER)/p' "$v/console.sh")
test "${f[-1]}" == -DNPE_VGATEXT_OWNER
gcc "${f[@]}" -c "$w/overlay/$n" -o "$w/retire/npe.o"
bash "$v/console.sh" "$c" "$w/overlay" "$w/retire" "$w/out"
test "$(grep -c '^flags=(' "$v/inline.sh")" == 1
read -r -a flags <<<"$(sed -n '/^flags=(/,/mcmodel=kernel)/p' "$v/inline.sh" |
    sed 's/^flags=(//; s/)$//' | tr '\n' ' ')"
test "${flags[-1]}" == -mcmodel=kernel
gcc "${flags[@]}" -c "$w/out/private.i" -o "$w/out/policy.o"
python3 -IB - "$w/out" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,str(Path('../../tl12').resolve()))
import qualify
for label in ('stock','private','policy'):
    data=(Path(sys.argv[1])/(label+'.o')).read_bytes()
    result=qualify.service(data, label!='stock', watched=True, worker=True)
    print(label, result['object_sha256'], len(result['calls']), 'static Linux sites')
PY
# Inspect the actual paired compilation unit. Resolve each call by relocation
# and function bounds. No address from an older paired build is reused.
python3 -IB - "$w/out" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,str(Path('../../tl11/package').resolve()))
import calls
for label in ('stock','private','policy'):
    data=(Path(sys.argv[1])/(label+'.o')).read_bytes()
    rows=calls.analyze(data,external=('getf','releasef'),internal=('vgatext_npe_service',))['calls']
    print(label, 'issuer sites', rows)
    if label=='stock':
        assert not rows
        continue
    assert {row['caller'] for row in rows} == {'vgatext_npe_session'}
    assert {row['target'] for row in rows} == {'vgatext_npe_service','getf','releasef'}
PY
