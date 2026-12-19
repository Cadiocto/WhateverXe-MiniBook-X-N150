"""Optional Linux amd64 replay from three checked source archives. No X display."""
import io
import json
from pathlib import Path
import subprocess as sp
import sys
import tarfile
import tempfile
from contract import GPU, build
import xkm9 as x
import xkm_writer9 as w

X11 = 'bbc78c46217174655c2b32b138ad119f3ac15f50808b4d0b3a2677a4b1afc950'
TYPES = 'f7b4942499eff2861a866423e2cb5b5bfd9490e134eace698fb63c5839f1e588'


def replay(src, base, includes):
    env = dict(PATH='/usr/bin:/bin', LC_ALL='C', HOME=str(base))
    def run(*cmd):
        return sp.check_output(cmd, cwd=base, env=env, text=True, timeout=100)
    deps = json.loads((GPU/'run008/deps.json').read_text())
    archives = {deps[name]['root']: deps[name]['sha256'] for name in ('xkbcomp', 'libxkbfile')}
    archives['libX11-1.8.14'] = X11
    for name, digest in archives.items():
        path = src/(name+'.tar.xz')
        x.check(x.sha(path.read_bytes()) == digest, name+' archive')
        with tarfile.open(path) as tar:
            tar.extractall(base, filter='data')
    # The rest of libX11 is provided by the host. Include the same canonical
    # table and initializer as 1.8.14 even if the host uses older Xlib defaults.
    misc = base/'libX11-1.8.14/src/xkb/XKBMisc.c'
    x.check(x.sha(misc.read_bytes()) == TYPES, 'XKBMisc.c')
    lines = misc.read_text().splitlines(keepends=True)
    (base/'canonical.c').write_text(''.join(lines[:26])+'\n#include <X11/Xlib.h>\n'
           '#include <X11/XKBlib.h>\n'+''.join(lines[40:128]))
    lib = base/'libxkbfile-1.2.0'
    app = base/'xkbcomp-1.5.0'
    cc = ['gcc','-m64','-D_GNU_SOURCE','-I'+str(includes),'-I'+str(lib/'include'),
          '-I'+str(lib/'include/X11/extensions')]
    so = base/'libxkbfile.so.1'
    def library(auto):
        run(*cc, '-O0', '-ftrivial-auto-var-init='+auto, '-DHAVE_STRNDUP', '-DHAVE_UNLOCKED_STDIO',
            '-fPIC', '-shared', '-Wl,-soname,libxkbfile.so.1', '-Wl,-z,defs',
            '-o',so,*sorted((lib/'src').glob('*.c')),'-l:libX11.so.6')
    library('zero')
    compiler = base/'xkbcomp'
    run(*cc, '-DHAVE_ASPRINTF','-DHAVE_REALLOCARRAY','-DDFLT_XKB_CONFIG_ROOT="/nonexistent"',
        '-DPACKAGE_VERSION="1.5.0"', '-DPACKAGE_STRING="xkbcomp 1.5.0"', '-DPACKAGE_NAME="xkbcomp"',
        '-include', 'X11/Xlib.h','-I'+str(app),'-O2',*sorted(app.glob('*.c')),
        'canonical.c','-L'+str(base),'-Wl,-rpath,$ORIGIN','-l:libxkbfile.so.1','-l:libX11.so.6',
        '-o',compiler)
    x.check(str(so) in run('ldd', compiler), 'wrong private library')
    print(run('gcc','-dumpfullversion').strip(), run(compiler,'-version').strip())
    def measure(label):
        outputs = []
        for n in range(8):
            dst = base/(label+'-'+str(n)+'.xkm')
            run(compiler,'-w','0','-xkm',x.INPUT,dst)
            outputs.append(dst.read_bytes())
        x.check(len(set(outputs)) == 1, 'same compiler settings differ')
        print(label, '8/8', len(outputs[0]), x.sha(outputs[0]))
        return outputs[0]
    zero = measure('original-zero')
    library('pattern')
    original = measure('original-pattern')
    diff = [i for i,(l,r) in enumerate(zip(zero,original)) if l!=r]
    print('original offsets',diff)
    x.check(zero == x.fixture() and len(original)==len(zero) and
            diff == [1075,1103,1127,1149,1153,1163], 'unwritten field classification')
    with io.StringIO() as stream:
        print('patched source',w.apply(lib,stream,build.port.edit))
    for auto in ('zero','pattern','uninitialized'):
        library(auto)
        w.validate_payload(measure('fixed-'+auto))
    print('fixed XKM 24/24 exact reference. No display or devices.')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        replay(Path(sys.argv[1]).resolve(), Path(tmp),
               Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path('/usr/include'))
