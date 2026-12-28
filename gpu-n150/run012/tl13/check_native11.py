"""Read-only, pinned TL12 native build 11 audit. Never loads or executes any archived binary."""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess as sp
import sys
import tempfile
import zipfile

def require(test, why):
    if not test:
        raise ValueError(why)

def binutils(*args):
    return sp.check_output(args, text=True, errors='replace', env={'LC_ALL':'C','PATH':'/usr/bin:/bin'})

def check(path):
    digest='19ff8308add79ed3b9be133470be8e214e30d160875ba3b7eeb697a849bf06f4'
    require(sha256(path.read_bytes()).hexdigest()==digest, 'use only the pinned review.zip from run 52306499965/1')
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as td:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())), 'CRC or duplicated entry')
        target=json.loads(z.read('TARGET.json'))
        require(target['run']==52306499965 and target['attempt']==1 and target['installable'] is False
                and target['physical_gpu']=='NOT_TESTED', 'wrong scope')
        elf=Path(td)/'sample.elf'
        symbols=[]
        for prof in ('paired','stock'):
            key='profiles/'+prof+'/'
            meta=json.loads(z.read(key+'TARGET.json'))
            paths={f'providers/{n}.elf':m['sha256'] for n,m in meta['providers'].items()}
            for v, m in meta['modules'].items():
                paths.update({f'{v}/{n}.elf':h for n,h in m.items()})
            require(len(paths)==20 and set(key+n for n in paths)=={n for n in z.namelist() if n.startswith(key) and n.endswith('.elf')},'ELF inventory')
            for n,expected in sorted(paths.items()):
                data=z.read(key+n)
                require(data[:4]==b'\x7fELF' and sha256(data).hexdigest()==expected,key+n)
                elf.write_bytes(data)
                table=binutils('readelf','-Ws',str(elf))
                for line in table.splitlines():
                    f=line.split()
                    if f and f[-1]=='vgatext_npe_check3':
                        symbols.append((key+n, 'import' if f[6]=='UND' else 'definition'))
                if prof=='paired' and n.endswith('/headless.elf'):
                    dis=binutils('objdump','-d','--no-show-raw-insn',str(elf))
                    body=dis.split('<i915_driver_probe_reserved>:',1)[1].split('\n\n',1)[0]
                    steps=['lea -0x6(%r8),%eax', 'cmp $0x3,%al', 'ja 823c8', '<i915n_private_prepare>', '823c8:', 'mov $0xffffffed,%ebx']
                    body=' '.join(body.split())
                    for step in steps:
                        require(step in body,n+' disassembly changed')
                        body=body.split(step,1)[1]
                    print(prof,n,'generation gate rejects Gen12 before private_prepare, -ENODEV')
                if prof=='paired' and n.endswith('/linuxkpi.elf'):
                    dis=binutils('objdump','-dr','--no-show-raw-insn',str(elf))
                    body=dis.split('<lkpi_npe_receipt_v1>:',1)[1].split('\n\n',1)[0]
                    require(len(re.findall(r'\bbcmp\b',body))==2 and not re.search(r'\bmemcmp\b',body),n+' DDI')
                    print(prof,n,'receipt bcmp relocations 2, memcmp 0')
        require(symbols==[('profiles/paired/providers/vgatext.elf','definition')], 'symbol set')
        print('40/40 ELF. vgatext_npe_check3: one definition, zero named imports in this set.')
        print('Indirect calls and external modules are outside this check. Physical GPU NOT TESTED.')

if __name__=='__main__':
    check(Path(sys.argv[1]))
