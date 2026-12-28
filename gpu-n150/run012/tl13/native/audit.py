#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""TL13 native run 12 only. Inspect original ZIP members as data, never load them."""
import argparse
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tl11/package'))
sys.path.insert(0, str(HERE.parents[1] / 'tl12'))
import calls
import qualify
import review as rv
from review import require

RUN = 52351992402
HEAD = '0f85fdef00a72b8f4a5f955cf08113f7d559b657'
PROBE = 'i915_driver_probe_reserved'
OWNER = 'vgatext_npe_check3'
PREPARE = 'i915n_private_prepare'
RECEIPT = 'lkpi_npe_receipt_v1'


def tool(*args):
    return sp.check_output(args, timeout=60, text=True, errors='replace',
                           env={'LC_ALL': 'C', 'PATH': '/usr/bin:/bin'})


def body(path, name):
    dump = tool('objdump', '-dr', '--no-show-raw-insn', '-j', '.text',
                '--disassemble=' + name, path)
    marker = '<' + name + '>:'
    require(dump.count(marker) == 1, 'missing or duplicate ' + name)
    return dump.split(marker)[1].split('\n\n', 1)[0]


def gate(dump):
    """Recognize the pinned amd64 GCC generation check. Follow its actual JA target."""
    rows = []
    for line in dump.splitlines():
        m = re.fullmatch(r'\s*([0-9a-f]+):\s+([^\s]+)\s*(.*)', line)
        if m and not m[2].startswith('R_X86_64_'):
            rows.append((int(m[1], 16), m[2], m[3]))
    offsets = {addr: i for i, (addr, _, _) in enumerate(rows)}
    require(list(offsets) == sorted(offsets) and len(offsets) == len(rows), 'instruction order')
    found = [i for i in range(len(rows)-2)
             if rows[i][1] == 'lea' and re.fullmatch(r'-0x6\(%r\w+\),%eax', rows[i][2])
             and rows[i+1][1:] == ('cmp', '$0x3,%al') and rows[i+2][1] == 'ja']
    require(len(found) == 1, 'expected one unsigned Gen6..9 check')
    i = found[0]
    require(re.fullmatch(r'[0-9a-f]+ <' + PROBE + r'\+0x[0-9a-f]+>', rows[i+2][2]),
            'JA must have an in-function target')
    target = int(rows[i+2][2].split()[0], 16)
    require(target in offsets, 'JA must land on a decoded instruction in probe')
    j = offsets[target]
    prepare = [k for k, (_, op, arg) in enumerate(rows)
               if op in ('call', 'callq') and arg.endswith('<'+PREPARE+'>')]
    require(len(prepare) == 1 and i+2 < prepare[0] < j, 'private prepare order')
    # Match the actual amd64 diagnostic and cleanup, including the two
    # paths around the nullable device load. A branch to anything else
    # needs manual review. Offsets in .rodata can change under ld -r.
    refs = {}
    for where, kind, value in re.findall(
            r'^\s*([0-9a-f]+):\s+(R_X86_64_\w+)\s+(\S+)', dump, re.M):
        refs.setdefault(int(where, 16), []).append((kind, value))

    def fixed(start, limit):
        require(not any(start <= off < limit for off in refs), 'unexpected relocation')

    fixed(rows[i][0], rows[i+3][0])
    fixed(rows[prepare[0]][0], rows[prepare[0]+1][0])

    def take(op, arg, reloc=False):
        nonlocal j
        require(j < len(rows) and rows[j][1] == op and re.fullmatch(arg, rows[j][2]),
                'unexpected instruction on refusal path, expected ' + op + ' ' + arg)
        addr = rows[j][0]
        j += 1
        if not reloc:
            fixed(addr, rows[j][0] if j < len(rows) else addr + 6)
        return addr

    def branch(op):
        addr = take(op, r'[0-9a-f]+ <' + PROBE + r'\+0x[0-9a-f]+>')
        dest = int(rows[j-1][2].split()[0], 16)
        require(dest in offsets, op + ' target')
        return addr, offsets[dest]

    def external(name):
        addr = take('call', r'[0-9a-f]+ <' + PROBE + r'\+0x[0-9a-f]+>', reloc=True)
        require(refs.get(addr + 1) in ([('R_X86_64_PC32', name+'-0x4')],
                                     [('R_X86_64_PLT32', name+'-0x4')]),
                'missing or wrong direct call to ' + name)
        return addr

    take('movzbl', '%r8b,%ebx')
    take('mov', '%r12,%rdi')
    take('test', '%r12,%r12')
    je, join = branch('je')
    load = take('mov', r'0x8\(%r12\),%rdi')
    require(join == j, 'both arms must join at lkpi_dev_dip')
    dip = external('lkpi_dev_dip')
    take('mov', '%ebx,%r8d')
    take('mov', r'\$0x0,%rcx', reloc=True)
    take('mov', r'\$0xffffffff,%edx')
    take('mov', '%rax,%rdi')
    take('mov', r'\$0x0,%rsi', reloc=True)
    take('xor', '%eax,%eax')
    reject = take('mov', r'\$0xffffffed,%ebx')
    # RBX is callee-saved. Require the precise cleanup calls and that
    # EBX reaches the result register before the saved RBX is restored.
    take('call', r'[0-9a-f]+ <__drm_illumos_printk>')
    take('mov', r'0x[0-9a-f]+\(%r12\),%rdi')
    external('intel_display_device_remove')
    take('mov', '%r13,%rdi')
    take('movq', r'\$0x0,0x[0-9a-f]+\(%r12\)')
    external('pci_disable_device')
    jump, destination = branch('jmp')
    j = destination
    epilogue = take('add', r'\$0x[0-9a-f]+,%rsp')
    result = take('mov', '%ebx,%eax')
    for register in ('%rbx', '%r12', '%r13', '%r14', '%r15'):
        take('pop', register)
    take('leave', '')
    end = take('ret', '')
    return dict(guard=rows[i][0], ja=rows[i+2][0], reject=target,
                prepare=rows[prepare[0]][0], je=je, load=load, join=dip,
                enodev=reject, jump=jump, epilogue=epilogue, result=result, ret=end)


def compare(before, after):
    require({k: n-before['guard'] for k, n in before.items()} ==
            {k: n-after['guard'] for k, n in after.items()},
            'probe branch topology changed during linking')


def receipt(dump):
    refs = re.findall(r'\bR_X86_64_\w+\s+((?:mem|b)cmp)\b', dump)
    require(refs == ['bcmp', 'bcmp'], 'receipt DDI call sites')
    return dict(bcmp=2, memcmp=0)


LINKS = ('lkpi_npe_gem_current', 'lkpi_npe_cutoff', 'lkpi_npe_quiesce', 'lkpi_npe_snapshot_v1')


def linked(obj, module, execbuffer):
    """Match both translation units to their own public .text anchors."""
    def rows(data):
        found = calls.analyze(data, external=LINKS, internal=())['calls']
        return sorted(found, key=lambda c: int(c['offset'], 16))

    def anchor(symbols, name):
        hits = [line.split() for line in symbols.splitlines()
                if line.split()[-2:] == ['T', name]]
        require(len(hits) == 1 and len(hits[0]) == 4, 'missing or ambiguous ' + name)
        return tuple(int(k, 16) for k in hits[0][:2])

    a, b, e = rows(obj), rows(module), rows(execbuffer)
    require({c['target'] for c in a} == set(LINKS), 'missing GEM or STOP call')
    require([(c['caller'].split('.')[0], c['target']) for c in e] ==
            [('i915n_check3_backing', 'lkpi_npe_gem_current')], 'execbuffer GEM call')
    shifted, bases = [], {}
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/'sample.elf'
        path.write_bytes(module)
        final = tool('nm', '-S', path)
        for data, sites, name in ((obj, a, 'i915_driver_probe'),
                                  (execbuffer, e, 'i915_gem_execbuffer2_ioctl')):
            path.write_bytes(data)
            start, size = anchor(tool('nm', '-S', path), name)
            end, linked_size = anchor(final, name)
            require(size == linked_size and size and end >= start, 'changed anchor ' + name)
            bases[name] = end - start
            shifted.extend(dict(c, offset=hex(int(c['offset'], 16) + bases[name]))
                           for c in sites)
    require(sorted(shifted, key=lambda c: int(c['offset'],16)) == b,
            'GEM or STOP sites differ between objects and module')
    return dict(input=a, execbuffer=e, offsets=bases, linked=b)


def inspect(path, profile, files, native):
    prefix = 'profiles/' + profile + '/'
    names = sorted(n[len(prefix):] for n in files if n.startswith(prefix) and n.endswith('.elf'))
    require(len(names) == 20, 'ELF inventory')
    symbols, probes, ddicalls = [], {}, {}
    paired = profile == 'paired'
    service = qualify.service(files[prefix+'providers/vgatext.elf'], paired, watched=True)
    for name in names:
        data = files[prefix+name]
        path.write_bytes(data)
        for line in tool('readelf', '-Ws', path).splitlines():
            fields = line.split()
            if len(fields) >= 8 and fields[7] == OWNER:
                symbols.append((name, 'import' if fields[6] == 'UND' else 'definition'))
        if profile != 'paired':
            continue
        label = name.split('/')[0]
        if name.endswith('/headless.elf'):
            final = gate(body(path, PROBE))
            key = label + '/i915n/headless64/'
            require(rv.read(native, key+'i915n') == data, 'wrong linked i915n')
            obj = rv.read(native, key+'obj/i915_driver.o')
            execbuffer = rv.read(native, key+'obj/gem/i915_gem_execbuffer.o')
            path.write_bytes(obj)
            source = gate(body(path, PROBE))
            compare(source, final)
            probes[label] = dict(input=source, linked=final, calls=linked(obj, data, execbuffer),
                                 execbuffer_sha256=rv.sha(execbuffer),
                                 object_sha256=rv.sha(obj),
                                 module_sha256=rv.sha(data))
        if name.endswith('/linuxkpi.elf'):
            ddicalls[label] = receipt(body(path, RECEIPT))
    require(symbols == ([('providers/vgatext.elf', 'definition')] if paired else []),
            'console symbol inventory changed, inspect entry path')
    require(set(probes) == set(ddicalls) == (set(rv.LABELS) if paired else set()),
            'missing headless module or LinuxKPI')
    return dict(elf=len(names), service=service, console_symbols=symbols, named_imports=0,
                headless_probe=probes, receipt_relocations=ddicalls)


def audit(archives, paired_only, review):
    require(not (paired_only and review), 'a full review requires both profiles')
    profiles = ('paired',) if paired_only else rv.PROFILES
    meta = rv.verify(Path(review[0]), review[1]) if review else None
    revision = meta['source']['review_commit'] if meta else HEAD
    src, _ = rv.source(HERE.parents[3], HEAD, revision)
    index = rv.obj((archives/'artifacts.json').read_bytes())
    records = rv.lookup(index, archives, src, RUN, 1, profiles)
    if meta:
        require(meta['run'] == RUN and meta['attempt'] == 1 and meta['source'] == src
                and records == meta['artifacts'], 'different review inputs')
    results = {}
    with tempfile.TemporaryDirectory() as work:
        for profile in profiles:
            files = rv.profile_files(src, RUN, 1, records, archives, profile)
            if meta:
                with zipfile.ZipFile(review[0]) as z:
                    require(all(rv.read(z, name) == data for name, data in files.items()),
                            'review contents differ from original archives')
            native = archives / (str(records[profile+'/native']['id'])+'.zip')
            with zipfile.ZipFile(native) as z:
                results[profile] = inspect(Path(work)/'sample.elf', profile, files, z)
    return dict(run=RUN, attempt=1, commit=HEAD, paired_only=paired_only,
                review_sha256=review[1] if meta else None, profiles=results, artifacts=records,
                scope='Static amd64 probe pattern in paired headless. Gen12 reaches the rejection branch. '
                      'Named imports in selected ELF only. Indirect calls and external modules unknown.',
                hardware='NOT_TESTED', state='HOLD')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument('--paired-only', action='store_true')
    opt.add_argument('--review', nargs=2, metavar=('ZIP', 'SHA256'))
    args = parser.parse_args()
    print(rv.encode(audit(args.archives, args.paired_only, args.review)).decode(), end='')
