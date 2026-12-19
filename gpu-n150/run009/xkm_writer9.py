"""Private libxkbfile adaptation and paired xkbcomp measurements (no display)."""
from pathlib import Path
import json
import os
import re
from xkm9 import INPUT, SOURCE_SHA, EXPECTED, check, sha, fixture

BEFORE = 'f4849e5cb1b0eb6e108ae22b8fc4f17157f0f262e3fcfa7810a4fcc74c9e54bd'
HEADER = 'beaeb7c909b47736e956c3103512c16120262ab59dacf4e7730e8892a5f0186f'
AFTER = '085c2f2f780f5d1a1161adcc541aab734ad820a3bb9be6d2cca8e99961f19b4b'
# Explicit pad, pad1 or pad2 members. Other padded aggregates in xkmout.c
# (e.g. shapeWire, overlay and doodad) are already zero-initialized upstream.
RECORDS = ('xkmKeyTypeDesc wire', 'xkmModsDesc p_entry', 'xkmModsDesc modsWire',
           'xkmBehaviorDesc b', 'xkmVModMapDesc v', 'xkmSectionDesc sectionWire',
           'xkmRowDesc rowWire', 'xkmGeometryDesc wire', 'xkmOutlineDesc olWire')
LABELS = {'server9': ('prefix', 'map9'), 'relocate': ('relocated9', 'moved9')}


def edits():
    return [(s+';', s+' = {0};') for s in RECORDS]


def apply(src, stream, edit):
    path = src/'src/xkmout.c'
    header = src/'include/X11/extensions/XKMformat.h'
    check(sha(path.read_bytes()) == BEFORE and sha(header.read_bytes()) == HEADER,
          'unexpected XKM writer or wire layout')
    edit(path, edits(), stream)
    check(sha(path.read_bytes()) == AFTER, 'XKM patched source')
    return AFTER


def validate_payload(data):
    expected = fixture()
    check(sha(expected) == EXPECTED and data == expected, 'XKM fixture mismatch')
    return sha(data)


def names(stem):
    return [stem+'.xkm', stem+'-2.xkm', stem+'-other-name.xkm', stem+'-4.xkm']


def measure(b, step):
    root, stem = LABELS[step]
    compiler = b.base/root/'bin/xkbcomp'
    deps = b.capture('ldd', compiler)
    copies = {}
    for i, name in enumerate(names(stem)):
        dest = b.base/name
        # The first file was produced by the original RUN009 command.
        if i:
            check(not dest.exists(), 'old XKM output')
            b.run(b.base, compiler, '-w', '0', '-xkm', INPUT, dest)
        check(dest.is_file() and not dest.is_symlink(), 'missing XKM')
        raw = dest.read_bytes()
        copies[name] = sha(raw)
        print('XKM', name, len(raw), copies[name], file=b.log, flush=True)
        validate_payload(raw)
        if i == 0:
            # Keep the actual synthetic test fixture for byte-level replay.
            (b.evidence/name).write_bytes(raw)
    if step == 'relocate':
        check((b.base/'map9.xkm').read_bytes() == (b.base/'moved9.xkm').read_bytes(),
              'moved XKB bytes')
    return dict(source=SOURCE_SHA, outputs=copies, ldd=deps)


def series(step, row, log, base, raw):
    root, stem = LABELS[step]
    proof = row['xkm_series']
    expected = names(stem)
    digest = validate_payload(raw)
    check(row['xkm'] == digest and proof['source'] == SOURCE_SHA and
          proof['outputs'] == dict.fromkeys(expected, digest), 'XKM measurements')
    commands = [cmd for cmd in row['commands'] if '-xkm' in cmd]
    check(len(commands) == len(expected), 'XKM command count')
    for cmd, name in zip(commands, expected):
        check(len(cmd) == 6 and cmd[:4] == [str(base/root/'bin/xkbcomp'), '-w', '0', '-xkm']
              and cmd[4].endswith('/gpu-n150/run009/map9.xkb') and cmd[5] == str(base/name)
              and log.count('XKM '+name+' '+str(len(raw))+' '+digest+'\n') == 1, 'XKM command '+name)
    check(len({cmd[4] for cmd in commands}) == 1, 'different XKB inputs')
    found = re.findall(r'^\s*libxkbfile\.so\.1\s+=>\s+(\S+)', proof['ldd'], re.M)
    check(proof['ldd'].strip() in log and len(found) == 1 and
          os.path.normpath(found[0]) == str(base/root/'lib/libxkbfile.so.1'), 'XKM provider')
    return commands[0][4]


def verify(ev, rows, runtime, base):
    from desktop import read
    delta = (ev/'r9-xkm.diff').read_text()
    check(rows['libxkbfile']['writer'] == AFTER and
          'XKM writer '+AFTER in read(ev, 'libxkbfile')[1], 'writer identity')
    changes = [s[1:].strip() for s in delta.splitlines() if s.startswith('+') and not s.startswith('+++')]
    check(changes == [v for _, v in edits()], 'writer edits')
    before, after = [(ev/(stem+'.xkm')).read_bytes() for _, stem in LABELS.values()]
    check(before == after and runtime['xkm'] == rows['relocate']['xkm'], 'moved XKB bytes')
    sources = [series(k, rows[k], read(ev, k)[1], base, raw)
               for k, raw in zip(LABELS, (before, after))]
    check(sources[0] == sources[1], 'different XKB paths')
    return dict(sha256=sha(before), size=len(before), repeats_per_prefix=4,
                source=SOURCE_SHA, writer=AFTER, physical_input='NOT TESTED')
