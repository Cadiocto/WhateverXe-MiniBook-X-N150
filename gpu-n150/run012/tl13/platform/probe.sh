#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Trace the actual PCI wrapper through the generation guard and its error
# cleanup. Never compile or enter MMIO, CLAIM, early probe or registration.
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?A0 or A1}")
i="$root/usr/src/contrib/linux/drivers/gpu/drm/i915"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
mkdir "$t/linux"
printf 'struct mutex { int held; };\n' >"$t/linux/mutex.h"
sed -n '/^const struct i915n_check3_owner \*$/,/^}/p' "$root/usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c" > "$t/offer.inc"
python3 -IB - "$i" "$t" <<'PY'
import sys
from pathlib import Path
src,out=map(Path,sys.argv[1:])
driver=(src/'i915_driver.c').read_text()
pci=(src/'i915_pci.c').read_text()
def body(s, entry):
    if s.count('\n'+entry)!=1:
        raise ValueError(entry)
    start=s.index('\n'+entry)
    return s[start:s.index('\n}',start)+2]+'\n'
reserved=body(driver,'static int i915_driver_probe_reserved(')
pre=reserved[:reserved.index('\n\tret = i915_driver_early_probe(')]
if not pre.index('GRAPHICS_VER(i915) > 9') < pre.index('i915n_private_prepare(i915)'):
    raise ValueError('recheck generation path')
prefix=body(driver,'static int i915n_private_prepare(')
if 'i915n_adln_preflight(i915, pdev)' in pre:
    assert pre.index('i915n_adln_preflight(i915, pdev)') < pre.index('GRAPHICS_VER(i915) > 9')
    if '#include "i915n_adln_runtime.h"' in driver:
        prefix+='#define ADLN_RUNTIME\n#include "runtime-fixture.h"\n'
    prefix+='#define ADLN_PREFLIGHT\nstatic noinline int'+body(driver,'i915n_adln_preflight(')
unit=prefix+'static struct drm_i915_private *'+body(driver,'i915_driver_create(')+pre+'''
    (void)display;
    (void)cleanup_ret;
    abort();
out_pci_disable:
    abort();
}
'''+body(driver,'int i915_driver_probe(')+body(pci,'bool i915_pci_resource_valid(')+\
    body(pci,'static bool intel_mmio_bar_valid(')+body(pci,'static int i915_pci_probe(')
(out/'probe.inc').write_text(unit)
PY
gcc -Wall -Wextra -Werror -O1 -std=gnu11 -I"$t" -I"$d" -I"$i" -fsanitize=address,undefined \
    -fno-sanitize-recover=all -no-pie "$d/probe.c" -o "$t/check"
"$t/check"
