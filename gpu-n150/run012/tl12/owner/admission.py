#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Trace the ADL-N table and replay the existing probe refusal on CPU."""
from pathlib import Path
import hashlib
import re
import subprocess as sp
import sys
import tempfile


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def check(src):
    linux = src/'usr/src/contrib/linux'
    i915 = linux/'drivers/gpu/drm/i915'
    ids = (linux/'include/drm/intel/pciids.h').read_text()
    table = (i915/'i915_pci.c').read_text()
    driver = (i915/'i915_driver.c').read_text()
    adln = ids.split('#define INTEL_ADLN_IDS(', 1)[1].split('\n\n', 1)[0]
    require('MACRO__(0x46D4,' in adln and ids.count('MACRO__(0x46D4,') == 1, 'PCI id')
    require('INTEL_ADLN_IDS(INTEL_VGA_DEVICE, &adl_p_info)' in table, 'ADL-N mapping')
    info = table.split('struct intel_device_info adl_p_info = {',1)[1].split('};',1)[0]
    require('GEN12_FEATURES,' in info and 'PLATFORM(INTEL_ALDERLAKE_P),' in info, 'platform')
    gen = table.split('#define GEN12_FEATURES',1)[1].split('\n\n',1)[0]
    require('GEN(12),' in gen, 'generation')
    outer = driver.split('int i915_driver_probe(',1)[1].split('\n}',1)[0]
    require(outer.index('lkpi_pci_probe_permitted(pdev)') < outer.index('ret = i915_driver_probe_reserved(pdev, ent);'), 'probe entry')
    probe = driver.split('static int i915_driver_probe_reserved(',1)[1].split('\n}',1)[0]
    branch = probe.split('#ifdef __illumos__',1)[1].split('#endif',1)[0]
    require(probe.index(branch) < probe.index('ret = i915n_private_prepare(i915);') <
            probe.index('ret = i915_driver_early_probe(i915);'), 'probe order')
    expr = re.search(r'if \((GRAPHICS_VER\(i915\).*?)\) \{(.*?)\n\t}', branch, re.S)
    require(expr and 'return -ENODEV;' in expr[2] and
            'pci_disable_device(pdev);' in expr[2], 'refusal')
    # Extract the predicate only. This harness has no device, kernel or service.
    text = """
#include <stdio.h>
#define GRAPHICS_VER(i915) gen
#define IS_VALLEYVIEW(i915) 0
#define IS_CHERRYVIEW(i915) 0
#define IS_GEN9_LP(i915) 0
#define IS_DGFX(i915) 0
static int refuse(int gen) { return !!(%s); }
int main(void) {
    for (int n=1; n<=20; ++n)
        if (refuse(n) != (n < 6 || n > 9)) return 1;
    return 0;
}
""" % expr[1]
    with tempfile.TemporaryDirectory() as work:
        binary = Path(work)/'predicate'
        sp.run(['gcc','-x','c','-std=c11','-Wall','-Werror','-o',binary,'-'],
               input=text, text=True, check=True)
        sp.run([binary], check=True)
    loc = driver[:driver.index(expr[1])].count('\n') + 1
    print(src.name, hashlib.sha256(driver.encode()).hexdigest(), 'i915_driver.c', loc)
    if 'i915n_adln_preflight(i915, pdev)' in probe:
        require(probe.index('i915n_adln_preflight(i915, pdev)') < probe.index(branch),
                'private preflight order')
        print('8086:46D4 -> ADLN -> adl_p_info -> Gen12. Private preflight precedes the',
              'generic ENODEV guard. 20 CPU predicate cases. No hardware.')
    else:
        print('8086:46D4 -> ADLN -> adl_p_info -> Gen12. Probe predicate rejects before',
              'private_prepare (-ENODEV). 20 CPU predicate cases. No hardware.')


if __name__ == '__main__':
    for name in ('A0', 'A1'):
        check(Path(sys.argv[1])/name)
