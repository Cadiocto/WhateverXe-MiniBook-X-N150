#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Exercise the machine-code check on local .o files with function boundaries
# retained (same inlining options as the native kflags.sh, host GCC/ld only).
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?staged tree after classify.diff}")
sdk=$(realpath "${2:?illumos headers}")
run=$(realpath "$here/../..")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
dir="$root/usr/src/contrib/linux/drivers/gpu/drm/i915"
cat >cc <<'CC'
#!/bin/bash
exec gcc "$@" -fno-inline-small-functions -fno-inline-functions-called-once \
    -fno-optimize-sibling-calls -fno-ipa-cp -fno-reorder-blocks-and-partition
CC
chmod +x cc
for mode in headless display; do
    for profile in paired stock; do
        for source in i915_driver intel_device_info; do
            CC="$PWD/cc" bash "$run/tl11/linux/compile.sh" "$root" "$sdk" "$mode" \
                "$dir/$source.c" "$source.o" i915 "$profile" > cc.log 2>&1 ||
                { tail -50 cc.log; exit 1; }
        done
        ld -r -o test.o i915_driver.o intel_device_info.o
        python3 -IB - "$here" "$profile" "$mode" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
from linked import inspect, IDS, require
path = Path('scratch.o')
moved = sys.argv[2] == 'paired'
def reject(data,order,module):
    try:
        inspect(path,data,order,module)
    except ValueError:
        return
    raise ValueError('bad order or damaged ID table passed')
rows=[]
for name, module in [('intel_device_info.o',False),('test.o',True)]:
    data = Path(name).read_bytes()
    rows.append(inspect(path,data,moved,module))
    reject(data,not moved,module)
    require(data.count(IDS) == 1, 'unique ID array in partial link')
    reject(data.replace(IDS,IDS[:-2]+b'\0\0'),moved,module)
require(rows[0] == rows[1], 'classifier changed at link')
print(sys.argv[2],sys.argv[3],rows[0]['caller'],rows[0]['relative_offset'],
      '4 invalid inputs rejected, host ld -r only')
PY
    done
done
