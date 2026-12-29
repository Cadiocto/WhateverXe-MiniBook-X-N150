# SPDX-License-Identifier: MIT
"""Reproduce the previous PE conversion and verify both completed EFI markers."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import rehearse as lab
from persistent import require


def rejected(program,kind):
    try:
        lab.check_marker(program,kind)
    except ValueError:
        return True
    return False


def exercise(prefix,root):
    for kind in ('stock','trial'):
        disk=lab.build(prefix,root,kind)
        fixed=(root/'boot.efi').read_bytes()
        sp.run(['objcopy','-j','.text','-j','.sdata','-j','.data','-j','.dynamic','-j','.dynsym',
                '-j','.rel','-j','.rela','-j','.reloc','--target=efi-app-x86_64',
                'marker.so','old.efi'],check=True,cwd=root)
        old=(root/'old.efi').read_bytes()
        # Older linkers may merge the constants into .data.
        print(kind,'prior PE missing constants:',rejected(old,kind))
        lab.check_marker(fixed,kind)
        copied=sp.check_output(['mtype','-i',disk,'::/EFI/BOOT/BOOTX64.EFI'])
        require(copied==fixed, 'wrong EFI image on FAT')
        for s in ('BootCurrent','BootNext','BootOrder','TL13-'+kind.upper()):
            b=s.encode('utf-16le')
            require(rejected(fixed.replace(b,b'\0'*len(b)),kind), 'accepted missing '+s)
        require(rejected(fixed,'trial' if kind=='stock' else 'stock'), 'accepted wrong role')
        print(kind,'new PE matched FAT byte for byte, 5 altered inputs rejected')


if __name__=='__main__':
    prefix = Path(sys.argv[1] if len(sys.argv)>1 else '/usr').resolve(strict=True)
    with tempfile.TemporaryDirectory() as work:
        exercise(prefix,Path(work))
