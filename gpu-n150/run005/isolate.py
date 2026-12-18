"""Generate review-only translation units in a new directory. No edits to DRM."""
import difflib
import hashlib
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REL = Path('usr/src/uts/intel/io/i915n')
UNIT = REL/'illumos/i915_illumos.c'
SOURCE = '76794cb5e41b8d37c74761ee2bbf71b9aaa4bee449f2299944fe8fa1b1670962'
ALIASES = 'b685adf822649b00de850ccb61a40d52f9a27538edf8e58301867b2549ff335c'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, digest):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, str(path))
    return data.decode('ascii')


def prepare(root, out):
    src = pinned(root/UNIT, SOURCE)
    aliases = pinned(root/REL/'i915n.aliases', ALIASES)
    ids = [int(x, 16) for x in re.findall(r'^pci8086,([0-9a-f]+)$', aliases, re.M)]
    require(len(ids) == len(set(ids)) == 183 and 0x46d4 not in ids, 'legacy IDs')
    out.mkdir()
    (out/'legacy.inc').write_text(','.join(hex(x) for x in ids)+'\n')
    shutil.copyfile(HERE/'preflight.h', out/'preflight.h')
    start = src.index('static int\ni915n_attach(')
    end = src.index('\n}', start)+2
    body = src[start:end]
    base = body.replace('i915n_attach(', 'baseline_attach(')
    # A missing snapshot always fails. The private KMOD copy has no live
    # producer. Only the standalone harness supplies synthetic records.
    fn = body.replace('static int\ni915n_attach(', 'static int __attribute__((__used__, __noinline__))\nn150_test_attach(')
    fn = fn.replace('ddi_attach_cmd_t cmd)', 'ddi_attach_cmd_t cmd,\n    const struct n150_snapshot *snapshot)')
    pos = fn.index('\tif (i915n_pci_driver')
    fn = fn[:pos]+'''\tif ((cmd != DDI_ATTACH && cmd != DDI_RESUME) ||
\t    n150_decide(snapshot, 0) != N150_LEGACY)
\t\treturn (DDI_FAILURE);
'''+fn[pos:]
    wrapper = body[:body.index('\tint ret;')]+'''\treturn (n150_test_attach(dip, cmd, NULL));
}'''
    edited = '#include "preflight.h"\n'+fn+'\n\n'+wrapper
    require(edited.index('n150_decide') < edited.index('i915n_con_attach_early')
            < edited.index('lkpi_pci_attach'), 'order')
    full = src[:start]+edited+src[end:]
    patch = ''.join(difflib.unified_diff(src.splitlines(True), full.splitlines(True),
                                       'a/'+str(UNIT), 'b/'+str(UNIT), n=0))
    require(patch == (HERE/'preflight.diff').read_text(), 'patch drift')
    (out/UNIT.name).write_text(full)
    (out/'functions.inc').write_text(base+'\n'+edited+'\n')
    print('pinned source', SOURCE, 'legacy IDs', len(ids), 'candidate',
          hashlib.sha256(full.encode()).hexdigest())


def check(root, sanitize=False):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/'copy'
        prepare(root, out)
        for display in [False, True]:
            cmd = ['gcc', '-m64', '-std=c11', '-Wall', '-Wextra', '-Werror', '-pedantic',
                   '-I', str(out), str(HERE/'trace.c'), '-o', str(out/'check')]
            cmd += ['-O1', '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    '-no-pie'] if sanitize else ['-O2']
            if display:
                cmd.append('-DI915N_DISPLAY')
            sp.run(cmd, check=True)
            sp.run([out/'check'], check=True)


if __name__ == '__main__':
    check(Path(sys.argv[1]), '--sanitize' in sys.argv)
