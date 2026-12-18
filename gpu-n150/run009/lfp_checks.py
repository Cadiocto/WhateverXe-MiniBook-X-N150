"""Generate exact-length arrays and test the portable C comparison under GCC."""
from pathlib import Path
from struct import unpack_from,pack_into
import subprocess as sp
import tempfile
from test_panel9 import HERE,tables


def vectors():
    data=dict(tables(5))
    ptr=data[41]
    old=unpack_from('<H',ptr,1)[0]
    for i in range(1,len(ptr),3):
        value=unpack_from('<H',ptr,i)[0]
        pack_into('<H',ptr,i,value-old+500)
    return bytes(ptr)+data[42]+data[58]


def run():
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/'parser'
        flags=['-std=c11','-Werror','-Wall','-Wextra','-Wconversion','-pedantic',
               '-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
               '-fno-omit-frame-pointer','-no-pie']
        sp.run(['gcc',*flags,HERE/'lfp9.c',HERE/'lfp_test.c','-o',exe],check=True)
        result=sp.check_output([exe],input=vectors())
        return 'gcc '+' '.join(flags)+'\n'+result.decode()


if __name__=='__main__':
    print(run(),end='')
