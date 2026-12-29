#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Static proof of the private ADL-N prefix for the specific #13 source."""
import argparse
from pathlib import Path
import re
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit as old
from audit import body, linked, qualify, receipt, require, rv, tool

RUN = 52463195996
HEAD = '32e131c01a6a6b80cf5f8116a2205ac905c447c1'
PREFLIGHT = 'i915n_adln_preflight'
OWNER = 'vgatext_npe_service'
PROBE = 'i915_driver_probe'
PREPARE = 'i915n_private_prepare'
EPOCH = 'lkpi_npe_probe_epoch'
RECEIPT = old.RECEIPT


def unique(hits, name):
    hits = list(hits)
    require(len(hits) == 1, 'expected one '+name+' got '+str(len(hits)))
    return hits[0]


class Code:
    def __init__(self, dump, name):
        self.dump = dump
        self.name = name
        self.rows, self.ix, self.refs = [], {}, {}
        for line in dump.splitlines():
            m = re.fullmatch(r'\s*([0-9a-f]+):\s+(\S+)\s*(.*)', line)
            if not m:
                continue
            addr = int(m[1], 16)
            if m[2].startswith('R_X86_64_'):
                require(addr not in self.refs, 'multiple relocations')
                self.refs[addr] = (m[2], m[3])
                continue
            require(not self.rows or addr > self.rows[-1][0], 'instruction order')
            self.ix[addr] = len(self.rows)
            self.rows.append((addr, m[2], m[3]))

    def point(self, i):
        return self.rows[i][0]

    def test(self, i, op, arg):
        return (0 <= i < len(self.rows) and re.fullmatch(op, self.rows[i][1])
                and re.fullmatch(arg, self.rows[i][2]))

    def check(self, i, op, arg):
        require(self.test(i, op, arg), f'{self.name} row {i} expected {op} {arg}')

    def jump(self, i, op):
        self.check(i, op, r'[0-9a-f]+ <'+self.name+r'\+0x[0-9a-f]+>')
        a = int(self.rows[i][2].split()[0],16)
        require(a in self.ix, 'branch destination')
        return self.ix[a]

    def direct(self, symbol):
        return unique((i for i in range(len(self.rows)) if self.test(
            i, 'callq?', '[0-9a-f]+ <'+symbol+'>')), symbol)

    def external(self, symbol):
        return [i for i,(addr,op,_) in enumerate(self.rows)
                if op in ('call','callq') and self.refs.get(addr+1) in
                [('R_X86_64_'+k, symbol+'-0x4') for k in ('PC32','PLT32')]]

    def fixed(self, i):
        require(not any(self.point(i) <= a < self.point(i+1) for a in self.refs),
                'relocated branch or compare')


def identity(f, p):
    prepare = f.direct(PREPARE)
    f.fixed(prepare)
    checks = []
    for value in ('0x46d48086', '0x80391e50', '0xc'):
        hit = unique((i for i in range(prepare) if f.test(
            i, 'cmp[bl]', r'\$'+value+r',0x[0-9a-f]+\(%r\w+\)')), 'PCI/Gen '+value)
        require(f.jump(hit+1,'jne') > prepare, 'unexpected identity failure path')
        f.fixed(hit)
        f.fixed(hit+1)
        checks.append(f.point(hit))
    again = unique(f.external(EPOCH), 'recheck')
    epoch = unique(p.external(EPOCH), 'initial epoch')
    owner = unique(p.external('lkpi_npe_probe_owner'), 'owner offer')
    require(checks == sorted(checks) and prepare < again and epoch < owner, 'offer order')
    return dict(pci=checks[0], subsystem=checks[1], gen12=checks[2],
                prepare=f.point(prepare), recheck=f.point(again),
                epoch=p.point(epoch), owner=p.point(owner))


def prefix(p):
    guard = unique((i for i in range(len(p.rows))
                    if p.test(i,'lea',r'-0x6\(%r\w+\),%eax') and
                    p.test(i+1, 'cmp', r'\$0x3,%al')), 'generation guard')
    reject = p.jump(guard+2, 'ja')
    p.check(guard-2, 'cmp', r'\$0xc,%r8b')
    reg = p.jump(guard-1, 'je')
    p.check(reg, 'cmpb', r'\$0x0,0x58\(%r\w+\)')
    first = p.jump(reg+1,'jne')
    require(reg+2 == reject, 'unregistered path')
    for i,offset in ((first,'48'),(first+2,'50')):
        p.check(i, 'cmpq', r'\$0x0,0x'+offset+r'\(%r\w+\)')
        require(p.jump(i+1,'jne') == reject, 'unexpected published minor path')
    call = p.direct(PREFLIGHT)
    require(call == first+6, 'minor check to preflight')
    p.check(call-2, 'mov', r'%r\w+,%rsi')
    p.check(call-1, 'mov', r'%r\w+,%rdi')
    p.check(call+1,'mov',r'%eax,%\w+')
    p.check(call+2,'test','%eax,%eax')
    p.jump(call+3,'jne')
    p.check(call+4, 'movzbl', r'0x[0-9a-f]+\(%r\w+\),%r8d')
    require(p.jump(call+5,'jmp') == guard, 'preflight success must rejoin guard')
    for i in [*range(guard-2,guard+3), reg, reg+1, *range(first,call+6)]:
        p.fixed(i)
    remove = unique((i for i in p.external('intel_display_device_remove')
                     if reject <= i < reject+24), 'display cleanup')
    disable = unique((i for i in p.external('pci_disable_device')
                      if remove < i < remove+6), 'PCI disable')
    # Native GCC preserves probe_reserved and sets EBX *before* cleanup.
    # Linux inlines that routine and assigns R13D after cleanup.
    native = p.name == old.PROBE
    positions = range(reject,remove) if native else range(disable+1,disable+12)
    enodev = unique((i for i in positions
                     if p.test(i,'mov',r'\$0xffffffed,%\w+')), 'ENODEV')
    p.fixed(enodev)
    refusal = old.gate(p.dump) if native else {}
    if native:
        require(refusal['reject']==p.point(reject) and refusal['enodev']==p.point(enodev),
                'different refusal branch')
        p.check(guard-3,'movzbl',r'0x2df0\(%rax\),%r8d')
        p.check(call+4,'movzbl',r'0x2df0\(%r12\),%r8d')
    return dict(test=p.point(guard-2),registered=p.point(reg),minors=p.point(first),
                preflight=p.point(call), rejoin=p.point(call+5), guard=p.point(guard),
                ja=p.point(guard+2), reject=p.point(reject), remove=p.point(remove),
                disable=p.point(disable), enodev=p.point(enodev),
                **{k:refusal[k] for k in ('epilogue','result','ret') if native})


def sg(path, *, native=False):
    hits = []
    for line in tool('objdump', '-d', '--no-show-raw-insn', '-j', '.text', path).splitlines():
        m = re.fullmatch(r'[0-9a-f]+ <([^>]+)>:', line)
        if m:
            caller = m[1]
        m = re.fullmatch(r'\s*([0-9a-f]+):\s+callq?\s+[0-9a-f]+ <i915n_check3_sg>', line)
        if m:
            hits.append((caller, int(m[1],16)))
    capture = 'i915n_check3_capture' if native else 'i915_gem_do_execbuffer'
    require(sorted(c.split('.')[0] for c,_ in hits) ==
            [capture,'i915n_check3_match'], 'SG snapshot and recheck')
    return dict(hits)


def probe(path):
    symbols = tool('nm','-S',path).splitlines()
    name = old.PROBE if any(x.endswith(' '+old.PROBE) for x in symbols) else PROBE
    gen = prefix(Code(body(path, name),name))
    ids = identity(Code(body(path,PREFLIGHT),PREFLIGHT),Code(body(path,PREPARE),PREPARE))
    return dict(function=name,prefix=gen,identity=ids)


def shift(original, final, base):
    require({k:v+base for k,v in original.items()} == final, 'different sites after ld -r')


def inspect(path, profile, files, native):
    prefix = 'profiles/' + profile + '/'
    names = sorted(n[len(prefix):] for n in files if n.startswith(prefix) and n.endswith('.elf'))
    require(len(names) == 20, 'ELF inventory')
    symbols, probes, ddicalls = [], {}, {}
    paired = profile == 'paired'
    service = qualify.service(files[prefix+'providers/vgatext.elf'], paired, watched=True, worker=True)
    for name in names:
        data = files[prefix+name]
        path.write_bytes(data)
        for line in tool('readelf', '-Ws', path).splitlines():
            fields = line.split()
            if len(fields) >= 8 and fields[7] == OWNER:
                symbols.append((name, 'import' if fields[6] == 'UND' else 'definition'))
        if not (paired and name.endswith('/headless.elf')):
            require(not any(x.endswith(' '+PREFLIGHT) for x in tool('nm','-S',path).splitlines()),
                    'unexpected private preflight')
        if not paired:
            continue
        label = name.split('/')[0]
        if name.endswith('/headless.elf'):
            final, sg_final = probe(path), sg(path,native=True)
            key = label + '/i915n/headless64/'
            require(rv.read(native, key+'i915n') == data, 'wrong linked i915n')
            obj = rv.read(native, key+'obj/i915_driver.o')
            execbuffer = rv.read(native, key+'obj/gem/i915_gem_execbuffer.o')
            path.write_bytes(obj)
            source = probe(path)
            require(source['function']==old.PROBE, 'expected native reserved probe')
            path.write_bytes(execbuffer)
            sg_input = sg(path,native=True)
            sites = linked(obj, data, execbuffer)
            require(source['function'] == final['function'], 'probe symbol')
            for k in ('prefix','identity'):
                shift(source[k],final[k],sites['offsets'][PROBE])
            shift(sg_input,sg_final,sites['offsets']['i915_gem_execbuffer2_ioctl'])
            probes[label] = dict(input=source, linked=final, calls=sites,
                                 sg_input=sg_input, sg_linked=sg_final,
                                 execbuffer_sha256=rv.sha(execbuffer),
                                 object_sha256=rv.sha(obj),
                                 module_sha256=rv.sha(data))
        if name.endswith('/linuxkpi.elf'):
            ddicalls[label] = receipt(body(path, RECEIPT))
    require(symbols == ([('providers/vgatext.elf', 'definition')] if paired else []),
            'console symbol inventory changed, inspect entry path')
    require(set(probes) == set(ddicalls) == (set(rv.LABELS) if paired else set()),
            'missing headless module or LinuxKPI')
    return dict(elf=len(names), service=service, service_symbols=symbols, service_imports=0,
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
                scope='Private ADL-N prepare before generation refusal in Paired headless. '
                      'Direct calls and offsets only. No external service issuer or hardware proof.',
                hardware='NOT_TESTED', state='HOLD')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument('--paired-only', action='store_true')
    opt.add_argument('--review', nargs=2, metavar=('ZIP', 'SHA256'))
    args = parser.parse_args()
    print(rv.encode(audit(args.archives, args.paired_only, args.review)).decode(), end='')
