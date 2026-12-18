#!/bin/bash
# Linux, as an ordinary user. Parameters: ax101-run217, extracted Evidence tree.
set -eu
test "$(id -u)" != 0
X=$(realpath "$1")
G=$(realpath "$2")
D=$(mktemp -d)
trap 'rm -rf -- "$D"' EXIT
python3 -B - "$X" "$G" "$D" <<'PY'
from pathlib import Path
import hashlib,sys,json
x,g,d=map(Path,sys.argv[1:])
records=json.loads((x/'driver/source.json').read_text())['after']
names={'if_iwx_illumos.c':'run106-generated-iwx-source.c','if_iwxvar.h':'run106-generated-iwxvar.h'}
if len(records)!=4: raise SystemExit('source count')
for path,h in records.items():
    f=d/path
    b=(g/names.get(f.name,f.name)).read_bytes()
    if hashlib.sha256(b).hexdigest()!=h: raise SystemExit(path)
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(b)
    print('MATCH',h,path)
PY
reg=$(realpath "${3:-$(dirname "$0")/if_iwxreg.h}")
echo "63c2418dd2cccedf8364375c9a5ca28f6555809065af5ca8f3555ec293091fe8  $reg" | sha256sum -c -
cp "$reg" "$D/src/ports/wifi/iwx/build/dev/pci/"
unset PYTHONOPTIMIZE PYTHONPATH
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
for t in scan217 tx217 tl14 rc2_radio tl23_radio rc3_join rc4_sta rc3_mutations;do
    python3 -B "$X/tests/$t.py" "$D"
done
python3 -B "$(dirname "$0")/rc4-bgqueue.py" "$G/run106-generated-iwx-source.c"
echo RC3_GUEST_REPLAY=PASS
