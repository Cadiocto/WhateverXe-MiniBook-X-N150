"""Private library unload, GLX client dependency coverage and iHD bindings."""
from pathlib import Path
import json,os,re
from contract import require,GPU
from relocate import MOVED,ORDERS
LIB=MOVED/'lib'


def clients():
    items=json.loads((GPU/'evidence/run009/glx-source.json').read_text())['imports']
    require(len(items)==len(set(items))==310 and all(re.fullmatch(r'gl[A-Z]\w+',n)
            for n in items),'GLX source')
    return items


def closed(row,order):
    lines=row['text'].splitlines()
    actual=[s for s in lines if s.startswith('CLOSE\t')]
    require(row['rc']==0 and actual==['CLOSE\t'+str(LIB/n) for n in reversed(order)],'dlclose order')
    return len(actual)


def glx(row):
    target=str(LIB/'libGL.so.1')
    lines=row['text'].splitlines()
    expected=['OPEN\t'+target]+['\t'.join(('SYMBOL',target,n,target)) for n in clients()]
    require(closed(row,['libGL.so.1'])==1 and lines==expected+['CLOSE\t'+target],
            'GLX symbol origin')
    return len(expected)-1


def bound(records):
    driver=str(LIB/'dri/iHD_drv_video.so')
    seen={}
    for line in records:
        m=re.search(r"binding file=(\S+) to file=(\S+): symbol '([^']+)'",line)
        if not m or os.path.normpath(m[1])!=driver:
            continue
        name=m[3]
        require(os.path.normpath(m[2])==str(LIB/'libdrm.so.2'),'runtime binding '+name)
        seen[name]=os.path.normpath(m[2])
    require(set(seen)=={'drmIoctl','drmGetDevice2','drmFreeDevice'},'incomplete iHD bindings')
    return seen


def check(data):
    require(data['binding_rc']==0,'binding process')
    return dict(closed={k:closed(data['startup'][k],order) for k,order in ORDERS.items()},
                gl=glx(data['gl_symbols']),bound=bound(data['bindings']))
