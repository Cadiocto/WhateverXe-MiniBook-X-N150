"""Compile two unchanged functions from a caller-supplied pinned Linux tree in
a temporary reference program with numeric PCI inputs. No ported code is linked
to or distributed with the candidate. Independent executables only.
"""
import hashlib
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

here = Path(__file__).resolve().parent
tree = Path(sys.argv[1])


def pinned(rel, h):
    b = (tree/rel).read_bytes()
    if hashlib.sha256(b).hexdigest()!=h:
        raise ValueError('Linux source pin '+rel)
    return b.decode()


src=pinned('arch/x86/kernel/early-quirks.c','ecbdad921b409704de1d278dcecb2f3bd420d98519e91204d3e1d03150ba8c1a')
hdr=pinned('include/drm/intel/i915_drm.h','a9767c413372bc1f834e929db13d46f211a0befbf1f7f49483fa0c77445684de')
oracle=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint16_t u16;
typedef uint64_t u64, resource_size_t;
#define __init
static unsigned lo,hi,g;
static unsigned read_pci_config(int n,int s,int f,int reg) {
    if (n||s!=2||f||(reg!=0xc0 && reg!=0xc4)) abort();
    return reg==0xc0?lo:hi;
}
static u16 read_pci_config_16(int n,int s,int f,int reg) {
    if (n||s!=2||f||reg!=0x50) abort();
    return (u16)g;
}
'''
oracle+="\n".join(line for line in src.splitlines() if line.startswith(("#define KB(","#define MB(")))+"\n"
for key in ('SNB_GMCH_CTRL','BDW_GMCH_GMS_SHIFT','BDW_GMCH_GMS_MASK',
            'INTEL_GEN11_BSM_DW0','INTEL_GEN11_BSM_DW1','INTEL_BSM_MASK'):
    oracle+=re.search(r'^#define\s+'+key+r'\s+.*$',hdr,re.M)[0]+'\n'
for fn in ('gen11_stolen_base','gen9_stolen_size'):
    begin=src.index('static resource_size_t __init '+fn+'(')
    oracle+=src[begin:src.index('\n}',begin)+2]+'\n'
oracle+=r'''
int main(void) {
    while (scanf("%u%u%u",&lo,&hi,&g)==3) {
        u64 size=gen9_stolen_size(0,2,0);
        printf("%llu %llu\n",(unsigned long long)gen11_stolen_base(0,2,0,size),(unsigned long long)size);
    }
    return 0;
}
'''
model=r'''
#define main previous_main
#include "test_candidate.c"
#undef main
int main(void) {
    unsigned lo,hi,g;
    unsigned long long start,bytes;
    while (scanf("%u%u%u%llu%llu",&lo,&hi,&g,&start,&bytes)==5) {
        struct memory m=map;
        struct span out;
        m.low=lo; m.high=hi; m.ggc=g;
        m.ownership=(struct span){PA,start,bytes};
        int rc=stolen(&target,&m,&out);
        printf("%d %llu %llu\n",rc,(unsigned long long)out.start,(unsigned long long)out.bytes);
    }
    return 0;
}
'''


def evaluate(exe, rows):
    buf=''.join(' '.join(map(str,row))+'\n' for row in rows)
    out=sp.check_output([exe],input=buf,text=True)
    parsed=[tuple(map(int,line.split())) for line in out.splitlines()]
    if len(parsed)!=len(rows):
        raise ValueError('output count')
    return parsed


with tempfile.TemporaryDirectory() as tmp:
    for label, code in [('linux',oracle),('candidate',model)]:
        path=Path(tmp)/label
        path.with_suffix('.c').write_text(code)
        cmd=['cc','-std=c11','-O2','-Wall','-Werror',str(path.with_suffix('.c')),'-o',str(path)]
        if label=='candidate':
            cmd+=['-I',str(here),str(here/'candidate.c')]
        sp.run(cmd,check=True)
    vectors=[(0x10800000+suffix,high,(k<<8)|0x73)
             for high in (1,9,65,112) for suffix in (0,1,0xfffff) for k in range(256)]
    reference=evaluate(Path(tmp)/'linux',vectors)
    observed=evaluate(Path(tmp)/'candidate',[v+b for v,b in zip(vectors,reference)])
    accept=0
    for v,b,y in zip(vectors,reference,observed):
        gms=v[2]>>8
        expected=(0,*b) if gms not in (0,255) else (6,0,0)
        if expected!=y:
            raise ValueError((v,b,y))
        accept+=not y[0]
    print('Linux 8d3ae592 gen11_stolen_base + gen9_stolen_size')
    print('validated',len(vectors),'matched allowed',accept,'rejected GMS=0/255',len(vectors)-accept)
    print('GMS=255 Linux calculation',reference[255][1],'bytes; offline policy refuses undocumented value')
