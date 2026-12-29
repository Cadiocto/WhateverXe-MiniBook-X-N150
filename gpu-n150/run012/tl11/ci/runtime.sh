#!/usr/bin/env bash
# Build the isolated TL11 variant of the pinned SDK and artifact checks.
set -euo pipefail
d=gpu-n150/run012/tl11/ci
[[ $# == 1 && ( $1 == paired || $1 == stock ) ]]
sha256sum -c "$d/base.sha256"
mkdir oi-tl11
cp -R gpu-n150/ci oi-tl11/ci
git apply --whitespace=error-all --directory=oi-tl11 "$d/native.diff"
cp "$d"/{linkage,overlay,diagnose,i86pc,external_sdk}.py oi-tl11/ci/
# End of the sourced SDK script, after the original manifests are complete.
cat >>oi-tl11/ci/gate_sdk_a01.sh <<'EXTERNAL'
python3 -IB "$C/external_sdk.py" capture "$provider" "$E" "$TL11_PROFILE"
EXTERNAL
bash "$d/../../tl12/client/stage.sh" oi-tl11/ci/client-src
bash -n oi-tl11/ci/client-src/build.sh

printf '%s\n' "$1" > oi-tl11/ci/profile.txt
python3 -IB oi-tl11/ci/i86pc.py --test
bash -n oi-tl11/ci/guest_a01.sh
bash -n oi-tl11/ci/gate_sdk_a01.sh
python3 -IB - "$d" "$1" <<'PY'
import sys, pathlib
for directory in [pathlib.Path('oi-tl11/ci'),pathlib.Path(sys.argv[1])]:
    for p in directory.glob('*.py'):
        compile(p.read_bytes(),str(p),'exec')
sys.path.insert(0,'oi-tl11/ci')
import inspect_a0_guest, inspect_a01, linkage
assert inspect_a0_guest.NEEDED["linuxkpi"] == inspect_a01.inspect_elf.NEED["linuxkpi"]
assert ('drv/rootnex' in inspect_a0_guest.NEEDED["linuxkpi"]) == (sys.argv[2]=='paired')
sys.path.insert(0,sys.argv[1])
import host
assert host.CI.samefile('gpu-n150/ci')
PY
