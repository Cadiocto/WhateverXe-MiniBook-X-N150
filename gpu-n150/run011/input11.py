"""Extract and compile the two original functions without editing a driver."""
from pathlib import Path
import tempfile,hashlib,subprocess as sp,sys
HERE=Path(__file__).resolve().parent
SUN='52af149d45480f74c252700df68be22708dcdde381227d856b21b2f04dfcc4dc'


def exercise(sanitize=False):
    data=(HERE/'upstream/sun_mouse.c').read_bytes()
    if hashlib.sha256(data).hexdigest()!=SUN:raise ValueError('reader identity')
    lines=data.splitlines(keepends=True)
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        (d/'sun.inc').write_bytes(b''.join(lines[:47]+lines[179:214]+lines[408:574]))
        cmd=['gcc','-std=c11','-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer']
        if sys.platform.startswith('sunos'):cmd+=['-m64','-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS']
        if sanitize:cmd+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie']
        sp.run([*cmd,'-I',d,HERE/'input11.c','-o',d/'probe'],check=True)
        return sp.check_output([d/'probe'],text=True,timeout=30)


if __name__=='__main__':print(exercise(True),end='')
