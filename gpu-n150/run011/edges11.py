"""Apply the relative-only DDX candidate to an isolated copy, never to the build."""
from pathlib import Path
import tempfile,hashlib,subprocess as sp
from input11 import HERE,SUN
from git11 import require


def exercise(sanitize=False):
    data=(HERE/'upstream/sun_mouse.c').read_bytes()
    require(hashlib.sha256(data).hexdigest()==SUN,'VUID input')
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        source=d/'sun_mouse.c'
        source.write_bytes(data)
        sp.run(['git','apply','--no-index',HERE/'vuid-edges.diff'],cwd=d,check=True)
        changed=source.read_bytes()
        start=changed.index(b'static void\nvuidReadInput(InputInfoPtr pInfo)\n{')
        end=changed.index(b'\n}',start)+2
        lines=data.splitlines(keepends=True)
        require(changed.count(b'preserveButtonEdges')==3 and
                b'xf86SetIntOption(pInfo->options, "PreserveButtonEdges", 0) == 1' in changed,'opt in only')
        (d/'sun.inc').write_bytes(b''.join(lines[:47]+lines[179:214])+changed[start:end]+b'\n')
        cmd=['gcc','-std=c11','-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer']
        if sanitize:cmd+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie']
        sp.run([*cmd,'-I',d,HERE/'edges11.c','-o',d/'edges'],check=True)
        return sp.check_output([d/'edges'],text=True,timeout=30)


if __name__=='__main__':print(exercise(True),end='')
