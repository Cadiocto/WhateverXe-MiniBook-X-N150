"""Static desktop qualification using recorded Meson, Ninja, ELF and Xorg evidence."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys


def require(cond,why):
    if not cond:
        raise ValueError(why)


def read(ev,key):
    row=json.loads((ev/'r8-trials.json').read_text())[key]
    raw=(ev/('r8-'+key+'.log')).read_bytes()
    require(row['log_sha256']==hashlib.sha256(raw).hexdigest(),key+' log hash')
    return row,raw.decode(errors='replace')


def dynamic(log):
    elf={}
    current=None
    for line in log.splitlines():
        if ' $ [' in line:
            cmd=ast.literal_eval(line.split(' $ ',1)[1])
            current=None
            if cmd[:2]==['elfdump','-d']:
                current=Path(cmd[2]).name
                require(current not in elf,'duplicate ELF')
                elf[current]={'needed':[]}
        elif current and re.match(r'^\s*\[\d+\]\s+(NEEDED|SONAME)\s+',line):
            kind=line.split()[1]
            if kind=='NEEDED':
                elf[current]['needed'].append(line.split()[-1])
            else:
                require('soname' not in elf[current],'duplicate SONAME')
                elf[current]['soname']=line.split()[-1]
    return elf


def mesa(row,log):
    indices=[int(n) for n in re.findall(r'^\[(\d+)/1580\]',log,re.M)]
    require(indices==list(range(1,1581)) and row['status']=='PASS' and row['rc']==0,'Ninja ledger')
    for section,key,value in [('Gallium','Drivers','iris'),('OpenGL','OpenGL','YES'),
             ('GLX','Provider','dri'),('EGL','Enabled','YES'),('GBM','Enabled','YES'),
             ('Vulkan','Drivers','NO'),('Video','APIs','NO'),('LLVM','Version','21.1.8')]:
        chunk=log.split('\n  '+section+'\n',1)[1].split('\n\n',1)[0]
        require(re.search(r'^ +'+key+r' +: '+re.escape(value)+r' *$',chunk,re.M),section)
    for marker in ('libiris_per_hw_ver120.a','libiris.a','libgallium-26.2.7.so','iris_dri.so',
                   'libdril_dri.so','libgbm.so.1','libEGL.so.1','libGL.so.1'):
        require(marker in log,marker)
    require('Installing symlink pointing to libdril_dri.so to ' in log,'DRI installation')
    elf=dynamic(log)
    common={'libgallium-26.2.7.so','libdrm.so.2','libxcb-dri3.so.0','libxcb-present.so.0'}
    expect={'iris_dri.so':{'libgbm.so.1','libLLVM.so.21.1'},
            'libGL.so.1':common|{'libxcb-glx.so.0'},'libEGL.so.1':common|{'libgbm.so.1'},
            'libgbm.so.1':{'libdrm.so.2'}}
    require(set(elf)==set(row['elf'])==set(expect),'Mesa ELF set')
    for n,deps in expect.items():
        require(elf[n]['soname']==('libdril_dri.so' if n=='iris_dri.so' else n)
                and deps<=set(elf[n]['needed']) and len(bytes.fromhex(row['elf'][n]))==32,n)
        elf[n]['sha256']=row['elf'][n]
    return dict(ninja=len(indices),elf=elf,drivers=['iris'],runtime='NOT TESTED',
                warnings=dict(Counter(re.findall(r'warning: [^\n]*\[(-W[^\]]+)\]',log))))


def audit(ev):
    row,log=read(ev,'mesa')
    result=mesa(row,log)
    controls=[('incomplete',log.replace('[1580/1580]','')),
              ('software',log.replace('Drivers         : iris','Drivers         : softpipe')),
              ('missing DRI3',log.replace('libxcb-dri3.so.0','missing')),
              ('wrong loader',log.replace('libdril_dri.so','other.so'))]
    result['rejected']=[]
    for reason,bad in controls:
        try:
            mesa(row,bad)
        except ValueError:
            result['rejected'].append(reason)
        else:
            raise ValueError('bad record accepted '+reason)
    return result


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
