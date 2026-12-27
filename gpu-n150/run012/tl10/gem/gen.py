"""Add one fork + partial unmap case to the existing extracted-body test."""
from pathlib import Path
import re, subprocess as sp, sys, shutil
root, old, out, seg, headers = map(Path, sys.argv[1:])
v = Path(__file__).resolve().parent
ddi = (root/'ddi/crates/ddi-sys/src/devmap.rs').read_text()
defs = []
for k in ('ACCESS', 'PROT', 'LOCK', 'UNLOCK'):
    name = 'DEVMAP_' + k
    m = re.search(r'^pub const ' + name + r': uint_t = ([0-9]+);$', ddi, re.M)
    assert m, name
    defs.append('pub const ' + name + ':u32=' + m[1] + ';')
print('candidate DDI', *defs)
# unload.sh has verified the blob. Extract both callback and final geometry.
sha, file = (old/'../platform/sources.sha1').read_text().splitlines()[0].split()
assert sp.check_output(['git', 'hash-object', str(seg/file)], text=True).strip() == sha
src = (seg/file).read_text()
ddh = (headers/'usr/src/uts/common/sys/ddidevmap.h').read_text()
code = ''
for key, text in [('DEVMAP_MAPPING_INVALID', ddh), ('DEVMAP_ALLOW_REMAP', ddh),
                  ('DEVMAP_DEVMEM_COOKIE', src), ('cookie_is_devmem', src)]:
    at = re.search(r'^#define\s+' + key + r'\b', text, re.M).start()
    end = text.index('\n', at)
    while text[end-1] == '\\':
        end = text.index('\n', end+1)
    code += text[at:end+1]
for name in ('devmap_handle_reduce_len', 'devmap_handle_unmap_head'):
    a = src.index('\nstatic void\n' + name + '(')
    code += src[a:src.index('\n}', a)+2] + '\n'
(out/'head.c').write_text(code)
unit = sp.check_output(['gcc', '-E', '-P', '-I'+str(out), str(v/'trim.c')], text=True)
target = out/'test-unload.i'
orig = target.read_text()
at = orig.rindex('int main(void)')
target.write_text(orig[:at] + unit + orig[at:])
for profile in ('historical', 'corrected'):
    work = out/profile
    work.mkdir()
    shutil.copyfile(old/'paired.py', work/'paired.py')
    host = (old/'host.rs').read_text()
    if profile == 'corrected':
        at = host.index('pub const DEVMAP_ACCESS')
        host = host[:at] + '\n'.join(defs) + '\n' + host[host.index('pub mod errno',at):]
    (work/'host.rs').write_text(host)
    test = (old/'paired.rs').read_text().split('fn main()')[0]
    if profile == 'corrected':
        test += 'const DDI_TYPES:[u32;4]=[sys::DEVMAP_ACCESS,sys::DEVMAP_PROT,sys::DEVMAP_LOCK,sys::DEVMAP_UNLOCK];\n'
    else:
        test += 'const DDI_TYPES:[u32;4]=[0;4];\n'
    test += 'const HISTORICAL:bool=' + str(profile == 'historical').lower() + ';\n'
    (work/'paired.rs').write_text(test + (v/'lost.rs').read_text())
