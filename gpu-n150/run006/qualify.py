"""Standalone tests on fixed source copies, never linking into a driver."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
R5 = HERE.parent / 'run005'
sys.path.insert(0,str(R5))
from isolate import prepare, require


def compile_c(source, out, sanitize, flags=()):
    options = ['-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
               '-fno-omit-frame-pointer','-no-pie'] if sanitize else ['-O2']
    sp.run(['gcc','-m64','-std=c11','-Wall','-Wextra','-Werror','-pedantic',
            *options,*flags,str(HERE/source),'-o',str(out)],check=True)


def properties(root, out, sanitize):
    prepare(root,out)
    text = (out/'functions.inc').read_text()
    anchor = 'static int\ni915n_attach('
    require(text.count(anchor) == 1, 'unique wrapper')
    wrapper = text[text.index(anchor):]
    old = 'i915n_attach(dev_info_t *dip, ddi_attach_cmd_t cmd)'
    call = 'return (n150_test_attach(dip, cmd, NULL));'
    require(wrapper.count(old) == wrapper.count(call) == 1,'NULL wrapper')
    # The only injected argument lives in this temporary translation unit.
    synthetic = wrapper.replace(old, '''synthetic_attach(dev_info_t *dip, ddi_attach_cmd_t cmd,
    const struct batch *b, const struct receipt *r)''').replace(call, '''struct n150_snapshot s;
    return (n150_test_attach(dip, cmd, decode(b,r,&s) ? &s : NULL));''')
    (out/'synthetic.inc').write_text(synthetic)
    for display in (False,True):
        flags = ['-I',str(out),'-I',str(R5)]
        if display:
            flags.append('-DI915N_DISPLAY')
        compile_c('properties.c',out/'props',sanitize,flags)
        sp.run([out/'props'],check=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        properties(Path(sys.argv[1]), Path(d)/'copy','--sanitize' in sys.argv)
