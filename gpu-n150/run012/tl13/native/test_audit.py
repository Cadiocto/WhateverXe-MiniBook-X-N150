#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile, relocate and decode a synthetic branch. No archived code is run."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit

ASM = """
.text
.type i915n_private_prepare,@function
i915n_private_prepare:
    ret
.size i915n_private_prepare,.-i915n_private_prepare
.type i915_driver_probe_reserved,@function
i915_driver_probe_reserved:
    lea -6(%r8),%eax
    cmp $3,%al
    ja .Lrefuse
    call i915n_private_prepare
    ret
.Lrefuse:
    mov $-19,%ebx
    ret
.size i915_driver_probe_reserved,.-i915_driver_probe_reserved
.type lkpi_npe_receipt_v1,@function
lkpi_npe_receipt_v1:
    call bcmp
    call bcmp
    ret
.size lkpi_npe_receipt_v1,.-lkpi_npe_receipt_v1
"""


def assemble(path, source):
    sp.run(['as', '--64', '-o', path, '-'], input=source, text=True, check=True)


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.obj = Path(tmp.name)/'sample.o'
        assemble(self.obj, ASM)

    def test_relocation(self):
        prefix = self.obj.parent/'prefix.o'
        linked = self.obj.parent/'module.o'
        assemble(prefix, '.text\n.fill 4097,1,0x90\n')
        sp.run(['ld', '-r', '-o', linked, prefix, self.obj], check=True)
        a = audit.gate(audit.body(self.obj, audit.PROBE))
        b = audit.gate(audit.body(linked, audit.PROBE))
        self.assertNotEqual(a['guard'], b['guard'])
        audit.compare(a, b)
        for key in b:
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit.compare(a, dict(b, **{key: b[key]+1}))

    def test_linked_calls(self):
        src = """.text
.type sites,@function
sites:
    call lkpi_npe_gem_current
    call lkpi_npe_cutoff
    call lkpi_npe_quiesce
    call lkpi_npe_snapshot_v1
    ret
.size sites,.-sites
"""
        assemble(self.obj, src)
        data = self.obj.read_bytes()
        assemble(self.obj, '.text\n.fill 4097,1,0x90\n'+src)
        result = audit.linked(data, self.obj.read_bytes())
        self.assertEqual(len(result['linked']), 4)
        self.assertNotEqual(result['linked'], result['input'])
        for text in [src.replace('call '+fn, 'nop') for fn in audit.LINKS] + [
                src.replace('call lkpi_npe_cutoff', 'nop\n    call lkpi_npe_cutoff'),
                src.replace('sites', 'foreign')]:
            assemble(self.obj, text)
            with self.subTest(text=text), self.assertRaises(ValueError):
                audit.linked(data, self.obj.read_bytes())

    def test_refusals(self):
        for old, new in (('-6(', '-5('), ('$3,', '$6,'), ('ja ', 'jae '),
                         ('ja .Lrefuse', 'ja .Lrefuse+1'),
                         ('call i915n_private_prepare', 'nop'),
                         ('mov $-19', 'jmp i915n_private_prepare\n    mov $-19'),
                         ('mov $-19', 'call i915n_private_prepare\n    mov $-19'),
                         ('mov $-19', 'mov $-22')):
            assemble(self.obj, ASM.replace(old, new))
            with self.subTest(new=new), self.assertRaises(ValueError):
                audit.gate(audit.body(self.obj, audit.PROBE))

    def test_receipt(self):
        dump = audit.body(self.obj, audit.RECEIPT)
        self.assertEqual(audit.receipt(dump), {'bcmp':2, 'memcmp':0})
        for replacement in ('memcmp', 'missing', 'bcmp\n  ab: R_X86_64_PC32 bcmp-0x4'):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                audit.receipt(dump.replace('bcmp', replacement, 1))

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            audit.audit(self.obj.parent, True, ['unused', '0'*64])
        with self.assertRaises(ValueError):
            audit.inspect(self.obj, 'paired', {}, None)


if __name__ == '__main__':
    unittest.main()
