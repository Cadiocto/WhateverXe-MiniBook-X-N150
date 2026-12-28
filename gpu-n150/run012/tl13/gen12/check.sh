#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux CPU test with the real i915 table and ABI. Input can be either side
# of classify.diff. Keep the candidate and the SDK untouched.
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?A0 or A1}")
sdk=$(realpath "${2:?illumos headers}")
run=$(realpath "$here/../..")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
dir=usr/src/contrib/linux/drivers/gpu/drm/i915
unit="$dir/intel_device_info.c"
mkdir -p "$dir"
cp "$root/$unit" "$unit"
if git apply -R --check "$here/classify.diff" 2>/dev/null; then
    git apply -R "$here/classify.diff"
    initial=after
else
    git apply --check "$here/classify.diff"
    initial=before
fi
cp "$unit" before.c
git apply --whitespace=error-all "$here/classify.diff"
cp "$unit" after.c
cmp "$initial.c" "$root/$unit"
python3 -IB - "$root/$dir/i915_driver.c" <<'PY'
from pathlib import Path
import re,sys
source=Path(sys.argv[1]).read_text()
create=source.split('\ni915_driver_create(',1)[1].split('\n}',1)[0]
probe=source.split('\nstatic int i915_driver_probe_reserved(',1)[1].split('\n}',1)[0]
early=source.split('\nstatic int i915_driver_early_probe(',1)[1].split('\n}',1)[0]
if 'intel_device_info_driver_create(i915, pdev->device, match_info);' not in create:
    raise ValueError('PCI identity changed')
if 'intel_device_info_runtime_init_early(dev_priv);' not in early:
    raise ValueError('late initialization changed')
match=re.search(r'if \((GRAPHICS_VER\(i915\) < 6.*?)\) \{([^{}]*)\}',probe,re.S)
if not match or 'return -ENODEV;' not in match[2]:
    raise ValueError('generation guard changed')
if not (probe.index('i915_driver_create(pdev, ent)') < match.start()
        < probe.index('i915n_private_prepare(i915)') < probe.index('i915_driver_early_probe(i915)')):
    raise ValueError('probe sequence changed')
Path('guard.inc').write_text('static bool generation_refused(struct drm_i915_private *i915) { return ('+
                             match[1]+'); }\n')
PY
cat >cc <<'CC'
#!/bin/bash
exec gcc -ffunction-sections -fdata-sections -I"$PWD" -ffile-prefix-map="$PWD"=/test "$@"
CC
chmod +x cc
compile() {
    CC="$PWD/cc" bash "$run/tl11/linux/compile.sh" "$root" "$sdk" "$mode" "$1" "$2" i915 "$profile" > cc.log 2>&1 ||
        { tail -50 cc.log; exit 1; }
}
for mode in headless display; do
    for profile in paired stock; do
        compile "$here/classify.c" matrix.o
        for stage in before after; do
            cp "$stage.c" "$unit"
            compile "$PWD/$unit" "$stage.o"
            gcc -Wall -Wextra -Werror -Wl,--gc-sections -no-pie matrix.o "$stage.o" "$here/runner.c" -o cases
            moved=0
            if [[ "$stage" == after && "$profile" == paired ]]; then moved=1; fi
            ./cases "$moved" > "$stage.out"
            test "$(tail -1 "$stage.out")" = '365 1 5 15 184 0'
            test "$(wc -l < "$stage.out")" = 356
        done
        cmp before.out after.out
        if [[ "$profile" == stock ]]; then
            cmp before.o after.o
            echo "$(basename "$root") $mode stock identical objects, late masks unchanged"
        else
            if cmp -s before.o after.o; then exit 1; fi
            echo "$(basename "$root") $mode paired 365 PCI entries, 184 supported predicates, 15 LP refusals restored, 5 ADL-N classified including 46D4 and rejected, 355 late masks unchanged"
        fi
    done
done
echo 'CPU only. No PCI probe, owner, MMIO or DMA.'
