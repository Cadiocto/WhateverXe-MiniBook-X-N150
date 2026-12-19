"""Reproduce a sufficient mechanism, without claiming the N02 call order."""
from pathlib import Path
import tempfile,hashlib,subprocess as sp
from git11 import require

HERE=Path(__file__).resolve().parent
BLOB='ceef0ce62183f72870ee2c1c6cdbde6c2a40ad2e'


def parts(raw):
    require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==BLOB,'winsys code')
    a=raw.index(b'struct dri_sw_displaytarget\n{')
    b=raw.index(b'static bool\ndri_sw_is_displaytarget_format_supported',a)
    c=raw.index(b'static void *\ndri_sw_displaytarget_map(',b)
    d=raw.index(b'static struct sw_displaytarget *\ndri_sw_displaytarget_from_handle',c)
    return raw[:raw.index(b'#ifdef HAVE_SYS_SHM_H')]+raw[a:b]+raw[c:d]


def exercise(sanitize=False):
    with tempfile.TemporaryDirectory() as w:
        tmp=Path(w)
        (tmp/'front_map11.h').write_bytes(parts((HERE/'upstream/dri_sw_winsys.c').read_bytes()))
        cmd=['gcc','-std=c11','-O1','-Wall','-Wextra','-Werror','-I',w,'-o',tmp/'front',HERE/'front11.c']
        if sanitize:cmd+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie']
        sp.run(cmd,check=True)
        return sp.check_output([tmp/'front'],text=True)


if __name__=='__main__':print(exercise(True),end='')
