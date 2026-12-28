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
    require(len(offsets) == len(rows), 'duplicate address')
    found = [i for i in range(len(rows)-2)
             if rows[i][1] == 'lea' and re.fullmatch(r'-0x6\(%r\w+\),%eax', rows[i][2])
             and rows[i+1][1:] == ('cmp', '$0x3,%al') and rows[i+2][1] == 'ja']
    require(len(found) == 1, 'expected one unsigned Gen6..9 check')
    i = found[0]
    target = int(rows[i+2][2].split()[0], 16)
    require(target in offsets, 'JA must land on a decoded instruction in probe')
    j = offsets[target]
    prepare = [k for k, (_, op, arg) in enumerate(rows)
               if op in ('call', 'callq') and arg.endswith('<'+PREPARE+'>')]
    require(len(prepare) == 1 and i+2 < prepare[0] < j, 'private prepare order')
    reject = None
    for addr, op, args in rows[j:j+48]:
        require(not op.startswith(('j', 'ret')) and '<'+PREPARE+'>' not in args,
                'reject path branches or enters private_prepare before errno')
        if op == 'mov' and re.fullmatch(r'\$0xffffffed,%\w+', args):
            reject = addr
            break
    require(reject is not None, 'reject block does not select -ENODEV')
    return dict(guard=rows[i][0], ja=rows[i+2][0], reject=target,
                prepare=rows[prepare[0]][0], enodev=reject)


def compare(before, after):
    require({k: n-before['guard'] for k, n in before.items()} ==
            {k: n-after['guard'] for k, n in after.items()},
            'probe branch topology changed during linking')


def receipt(dump):
    refs = re.findall(r'\bR_X86_64_\w+\s+((?:mem|b)cmp)\b', dump)
    require(refs == ['bcmp', 'bcmp'], 'receipt DDI call sites')
    return dict(bcmp=2, memcmp=0)


LINKS = ('lkpi_npe_gem_current', 'lkpi_npe_cutoff', 'lkpi_npe_quiesce', 'lkpi_npe_snapshot_v1')


def linked(obj, module):
    """The input driver's GEM and STOP direct calls must survive ld -r."""
    def rows(data):
        found = calls.analyze(data, external=LINKS, internal=())['calls']
        require({c['target'] for c in found} == set(LINKS), 'missing GEM or STOP call')
        return sorted(found, key=lambda c: int(c['offset'], 16))

    def relative(items):
        first = int(items[0]['offset'], 16)
        return [(int(c['offset'], 16) - first, c['caller'], c['target']) for c in items]

    a, b = rows(obj), rows(module)
    require(relative(a) == relative(b), 'GEM or STOP call moved relative to its peers')
    return dict(input=a, linked=b)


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
            path.write_bytes(obj)
            source = gate(body(path, PROBE))
            compare(source, final)
            probes[label] = dict(input=source, linked=final, calls=linked(obj, data),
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
