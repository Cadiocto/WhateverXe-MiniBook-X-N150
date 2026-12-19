"""Extend the preserved map experiment to softpipe transfers and surface lifetime."""
from pathlib import Path
import subprocess as sp,sys,tempfile
import front11
from git11 import require,oid

HERE=Path(__file__).resolve().parent
PINS={'sp_texture.c':'dafb4eedeca9cbf3ef5a7c81a59eeb6fb7f5037d',
      'sp_flush.c':'a5c786d6e0ea6ee4e7c5bcaaafd15dce8f5b47a4',
      'sp_tile_cache.c':'6ef909dcd4f75d9242144fbb2f3cec7fd8c7a8ab'}


def functions(folder):
    pieces=[]
    for name,prefix in [('sp_flush.c',b'bool\nsoftpipe_flush_resource('),
                        ('sp_texture.c',b'static void *\nsoftpipe_transfer_map('),
                        ('sp_texture.c',b'static void\nsoftpipe_transfer_unmap('),
                        ('sp_tile_cache.c',b'void\nsp_tile_cache_set_surface(')]:
        raw=(folder/(name+'.txt')).read_bytes()
        require(oid(raw)==PINS[name],'Mesa source '+name)
        start=raw.index(prefix)
        pieces.extend([raw[:raw.index(b'#include')],raw[start:raw.index(b'\n}',start)+2]])
    return b'\n'.join(pieces)+b'\n'


def exercise(folder,sanitize=True):
    with tempfile.TemporaryDirectory() as w:
        tmp=Path(w)
        (tmp/'soft.inc').write_bytes(functions(folder))
        (tmp/'front_map11.h').write_bytes(front11.parts((HERE/'upstream/dri_sw_winsys.c').read_bytes()))
        harness=(HERE/'front11.c').read_text().split('static int replay(')[0]
        harness=harness.replace('struct sw_winsys { int unused; };','''struct sw_winsys {
            void *(*displaytarget_map)(struct sw_winsys *,struct sw_displaytarget *,unsigned);
            void (*displaytarget_unmap)(struct sw_winsys *,struct sw_displaytarget *);
        };''')
        (tmp/'fixture.inc').write_text(harness)
        cmd=['gcc','-std=c11','-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer']
        if sanitize:cmd+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie']
        sp.run([*cmd,'-I',w,HERE/'nested11.c','-o',tmp/'trial'],check=True)
        return sp.check_output([tmp/'trial'],text=True,timeout=20)


if __name__=='__main__':print(exercise(Path(sys.argv[1])),end='')
