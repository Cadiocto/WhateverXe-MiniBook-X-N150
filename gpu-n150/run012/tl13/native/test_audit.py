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
.type __drm_illumos_printk,@function
__drm_illumos_printk:
    ret
.size __drm_illumos_printk,.-__drm_illumos_printk
.type i915_driver_probe_reserved,@function
i915_driver_probe_reserved:
    lea -6(%r8),%eax
    cmp $3,%al
    ja .Lrefuse
    call i915n_private_prepare
    ret
.Lreturn:
    add $0x18,%rsp
    mov %ebx,%eax
    pop %rbx
    pop %r12
    pop %r13
    pop %r14
    pop %r15
    leave
    ret
.Lrefuse:
    movzbl %r8b,%ebx
    mov %r12,%rdi
    test %r12,%r12
    je .Ljoin
    mov 8(%r12),%rdi
.Ljoin:
    call lkpi_dev_dip
    mov %ebx,%r8d
    mov $0,%rcx
    mov $-1,%edx
    mov %rax,%rdi
    mov $0,%rsi
    xor %eax,%eax
    mov $-19,%ebx
    call __drm_illumos_printk
    mov 0x2150(%r12),%rdi
    call intel_display_device_remove
    mov %r13,%rdi
    movq $0,0x2150(%r12)
    call pci_disable_device
    jmp .Lreturn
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
        src += """.globl i915_driver_probe
.type i915_driver_probe,@function
i915_driver_probe:
    ret
.size i915_driver_probe,.-i915_driver_probe
"""
        gem = """.text
.globl i915_gem_execbuffer2_ioctl
.type i915_gem_execbuffer2_ioctl,@function
i915_gem_execbuffer2_ioctl:
    ret
.size i915_gem_execbuffer2_ioctl,.-i915_gem_execbuffer2_ioctl
.type i915n_check3_backing,@function
i915n_check3_backing:
    call lkpi_npe_gem_current
    ret
.size i915n_check3_backing,.-i915n_check3_backing
"""
        assemble(self.obj, src)
        data = self.obj.read_bytes()
        assemble(self.obj, gem)
        second = self.obj.read_bytes()

        def linked(a, b):
            out = self.obj.parent/'module.o'
            extra = self.obj.parent/'exec.o'
            assemble(self.obj, a)
            assemble(extra, '.text\n.fill 4097,1,0x90\n'+b)
            sp.run(['ld', '-r', '-o', out, extra, self.obj], check=True)
            return out.read_bytes()

        result = audit.linked(data, linked(src, gem), second)
        self.assertEqual(len(result['linked']), 5)
        self.assertNotEqual(result['linked'], result['input'])
        for text in [src.replace('call '+fn, 'nop') for fn in audit.LINKS] + [
                src.replace('call lkpi_npe_cutoff', 'nop\n    call lkpi_npe_cutoff'),
                src.replace('sites', 'foreign')]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                audit.linked(data, linked(text, gem), second)
        for text in (gem.replace('i915n_check3_backing', 'foreign'),
                     gem.replace('i915_gem_execbuffer2_ioctl', 'other'),
                     gem.replace('call lkpi_npe_gem_current', 'nop'),
                     gem.replace('call lkpi_npe_gem_current',
                                 'call lkpi_npe_gem_current\n    call lkpi_npe_gem_current')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                audit.linked(data, linked(src, text), second)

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

    def test_refusal_branch(self):
        record = audit.gate(audit.body(self.obj, audit.PROBE))
        self.assertLess(record['je'], record['load'])
        self.assertLess(record['load'], record['join'])
        self.assertLess(record['join'], record['enodev'])
        self.assertLess(record['epilogue'], record['result'])
        self.assertLess(record['result'], record['ret'])
        dump = audit.body(self.obj, audit.PROBE)
        for key in ('guard', 'ja', 'prepare', 'je', 'enodev', 'result', 'ret'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit.gate(dump + f"\n{record[key]:x}: R_X86_64_PC32 external-0x4")
        for old, new in (
                ('test %r12,%r12', 'test %r13,%r13'),
                ('je .Ljoin', 'jne .Ljoin'),
                ('je .Ljoin', 'je .Ljoin+1'),
                ('je .Ljoin', 'je .Ljoin+5'),
                ('je .Ljoin', 'je .Lreturn'),
                ('je .Ljoin', 'je i915n_private_prepare'),
                ('mov 8(%r12),%rdi', 'mov 8(%r12),%rbx'),
                ('mov 8(%r12),%rdi', 'ret'),
                ('call lkpi_dev_dip', 'call other'),
                ('call lkpi_dev_dip', 'call *%rax'),
                ('mov $-19,%ebx', 'mov $-19,%eax'),
                ('mov $-19,%ebx', 'mov $-19,%ebx\n    xor %ebx,%ebx'),
                ('call __drm_illumos_printk', 'call i915n_private_prepare'),
                ('call intel_display_device_remove', 'call other'),
                ('call pci_disable_device', 'call other'),
                ('jmp .Lreturn', 'jmp .Lreturn+1'),
                ('jmp .Lreturn', 'jmp .Lrefuse'),
                ('mov %ebx,%eax', 'mov %ecx,%eax'),
                ('pop %r14', 'pop %rax')):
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
