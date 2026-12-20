#!/bin/bash
# Supplement to the outer receipt. Use only a verified TL74 handoff.
# Original program and assertions remain intact in the ZIP and input tree.
set -euo pipefail
export PATH=/usr/bin:/bin
test "$(id -u)" != 0 && test "$(uname -s)" = Linux
kit=$(realpath "$1")
( cd "$kit";sha256sum --quiet -c SHA256SUMS )
runner="$kit/replay-rc5.sh"
grep -q '1.4.19.*tl72' "$runner"
{
    sed -n '1,42p;140,142p;158p' "$runner"
    cat <<'ADDITIONAL'
python3 -IB - "$X/tests" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
s=(d/'migration64.py').read_text()
assert s.count('    frozen=owner()')==1
seed="""    marker=home/'.config/ax101-wifi/run216/.initial-wpa'
    marker.write_text(json.dumps(['0'*32,1.0,'1'*64]))
    marker.chmod(0o600)
    initial=marker.read_bytes()
"""
check="""    assert marker.read_bytes()==initial and marker.stat().st_mode&0o777==0o600
    print('MARKER74=PASS',d1)
"""
s=s.replace('    frozen=owner()',seed+'    frozen=owner()')
s=s.replace("    print('MIGRATION74=PASS'",check+"    print('MIGRATION74=PASS'")
(d/'marker-test.py').write_text(s)
PY
ADDITIONAL
    sed -n '159s,migration64.py,marker-test.py,p' "$runner"
} | bash -c 'source /dev/stdin' "$runner" package
