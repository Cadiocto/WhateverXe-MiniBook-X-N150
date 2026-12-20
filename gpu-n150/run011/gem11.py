"""Generate an unmodified subset of the pinned MIT source for this experiment."""
from pathlib import Path
import tempfile,hashlib,subprocess as sp,sys,json
HERE=Path(__file__).resolve().parent
DIGEST='517983ad186a27c582e820481ff0e569b22da19a93a5761028ec8628b1261e8c'


def exercise(sanitize=False,source=None,payload=None):
    data=(HERE/'upstream/i915_gem_create.c').read_bytes()
    if hashlib.sha256(data).hexdigest()!=DIGEST:raise ValueError('source drift')
    tables=json.loads((HERE.parent/'evidence/run010/k02-tables.json').read_text())
    for name in ('headless','display'):
        entry,=[row for row in tables[name]['rows'] if row['name']=='I915_GEM_CREATE']
        if entry!=dict(name='I915_GEM_CREATE',handler='i915_gem_create_ioctl',cmd='c010645b',flags=32):
            raise ValueError('registration')
    lines=data.splitlines(keepends=True)
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        (d/'create.inc').write_bytes(b''.join(lines[:4]+lines[19:164]+lines[222:239]))
        cmd=['gcc','-std=c11','-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer']
        if sys.platform.startswith('sunos'):cmd+=['-m64','-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS']
        if sanitize:cmd+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie']
        sp.run([*cmd,'-I',d,'-I',HERE,source or HERE/'gem11.c','-o',d/'probe'],check=True)
        return sp.check_output([d/'probe'],input=payload,text=True,timeout=30)


if __name__=='__main__':print(exercise(True),end='')
