#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux only. Compile the exact CHECK-3 SG walker, use TL11 CPU fixture types.
# Does not touch the live checkout, device, page tables or CI.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?pass the gpu-n150/run012 directory}")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$root"
files=(tl11/kernel/i915n_guard.inc tl13/iris/shape.h tl12/iris/check.sh)
mkdir -p "$t"/{before,after,linux}
for version in before after; do cp --parents "${files[@]}" "$t/$version"; done
if [[ ${2:-} == applied ]]; then
    patch --fuzz=0 --batch --reverse -s -p3 -d "$t/before" < "$d/sg39.diff"
else
    patch --fuzz=0 --batch --forward -s -p3 -d "$t/after" < "$d/sg39.diff"
fi
printf 'struct mutex { int held; };\n' > "$t/linux/mutex.h"
python3 -IB - "$t" <<'PY'
import json
from pathlib import Path
import sys
t=Path(sys.argv[1])
unit=Path("tl11/first/followup/unit.c").read_text()
def between(a,b):
    offset=unit.index(a)
    return unit[offset:unit.index(b,offset)]
# Use the existing host primitives, omitting unused ioctl and UAPI helpers.
mock=(between('#include <assert.h>','#define __user')
      +between('typedef uint32_t u32;', 'static struct drm_gem_object source;')
      +between('struct drm_i915_gem_object {','struct intel_timeline {')
      +between('struct i915_gpu_error {','struct intel_gt {')
      +between('struct drm_i915_private {','struct eb_fence {')
      +between('struct i915_vma {','#define rcu_access_pointer')
      +between('#define i915_vma_is_pinned','#define i915_vma_is_bound'))
(t/'mock.h').write_text(mock)
assert 'info->dma_mask_size != 39' in Path('tl13/gen12/runtime.diff').read_text()
ledger=json.loads(Path('tl13/vm/account7.json').read_text())['iris']
bos=ledger['objects']
assert len(bos)==9 and sum(o['pages'] for o in bos)==725
assert sum(o['gate_contract_pages'] for o in bos)==3
with (t/'objects.inc').open('w') as f:
    for i, o in enumerate(bos):
        assert o['index']==i
        gva=int(o['gva48'],16)
        assert 0<gva<(1<<48) and gva%4096==0
        print('{%sULL, %d, %d},'%(hex(gva),o['pages'],o['gate_contract_pages']),file=f)
for version in ('before','after'):
    data=(t/version/'tl11/kernel/i915n_guard.inc').read_text()
    start=data.index('#define I915N_SG_LIMIT')
    end=data.index('\n}',data.index('static bool i915n_check3_sg(',start))+2
    (t/version/'sg.inc').write_text(data[start:end]+'\n')
PY
for v in before after; do
    gcc -std=gnu11 -Wall -Wextra -Werror -O1 -g -no-pie \
        -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer \
        -I"$t" -I"$t/$v" -Itl11/first -Itl11/kernel "$d/sg39.c" -o "$t/$v/test"
    "$t/$v/test" "$v"
done
bash -n "$t/after/tl12/iris/check.sh"
patch --fuzz=0 --batch --reverse -s -p3 -d "$t/after" < "$d/sg39.diff"
for f in "${files[@]}"; do cmp "$t/after/$f" "$t/before/$f"; done
echo 'Patch reverses exactly. RAM only. No DMA ownership or hardware result.'
