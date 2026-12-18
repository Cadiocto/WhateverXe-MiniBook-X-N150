"""Confirm the source anchors independently from the A1/N4 binary comparison."""
from pathlib import Path
import hashlib
import sys

PINS="""080c346a80348b719bbbbc950ac517f04e93791e187f85dada80f5ab22511a3a  intel/ml/modstubs.S
ba7a50af75798dedbeac69838479223f55a179e0c143a75d16fd9074f41c6c9d  common/os/modsubr.c
e32e43bf6b2a94a71ea77c89b4336aa2ea0a60cc75e63e274dfbc4f255e36f32  common/sys/fs/snode.h
cfc3019088966ab2f8add218131488ae77a8774f654d7effa6afb0a5d2a0292e  common/vm/page.h
4a7ab22ab696a405b75c6b2c727055e838c4f79ad16fedbd489ec5bd3fa847ee  common/vm/vm_page.c
232084373b952013ee855716c8d6fd7420d8f9ab7f1214691b2d512b40b70060  common/krtld/kobj.c
ea79f041f9abdcdd80e0f3b770d6242004b55c98c3fdc4f94267ee26c88ff5a2  common/fs/specfs/specsubr.c
707c90e03875a382ccfac8040c0933507151747a9c3b92c1684b07e3d6e98f36  common/sys/vnode.h
924e7dbd0d0228dcddbe21671435497d5db047c2f2aaaf45db084648f8639be0  common/sys/types.h"""


def check(root):
    src={}
    for l in PINS.splitlines():
        h,p=l.split('  ')
        b=(root/p).read_bytes()
        if hashlib.sha256(b).hexdigest()!=h:
            raise ValueError('wrong source '+p)
        src[p]=b.decode()
        print(h,p)

    def order(name,*tokens):
        s=src[name]
        i=0
        for t in tokens:
            i=s.index(t,i)+len(t)
    order('common/krtld/kobj.c','kobj_lookup_all(struct module *mp, char *name, int include_self)\n{',
          'for (mlp = mp->head;', 'lookup_one(mlp->mp, name)','kobj_lm_lookup(KOBJ_LM_PRIMARY)')
    order('intel/ml/modstubs.S','STUB_NO_UNLOADABLE(', 'MODS_INSTALLED','MODS_INSTFCN',
          'INDIRECT_JMP_REG(rax)','MODULE(specfs,fs);','NO_UNLOAD_STUB(specfs, makespecvp,',
          'nomod_zero);','NO_UNLOAD_STUB(specfs, specfind,','nomod_zero);')
    order('common/os/modsubr.c','nomod_zero()','return (0);')
    order('common/sys/types.h','typedef ulong_t\tdev_t;')
    order('common/sys/vnode.h','typedef enum vtype','VCHR\t= 4','} vtype_t;')
    for n in ('specfind','makespecvp'):
        order('common/sys/fs/snode.h','struct vnode *'+n+'(dev_t, vtype_t);')
        order('common/fs/specfs/specsubr.c',n+'(dev_t dev, vtype_t type)')
    order('common/vm/page.h','#ifdef DEBUG\n#define\tVM_STATS\n#endif')
    order('common/vm/vm_page.c','#ifdef VM_STATS','uint_t\talloc_pages[9];')
    print('9 gate inputs, direct resolution, specfs stubs and definitions, DEBUG VM_STATS')


if __name__=='__main__':
    check(Path(sys.argv[1]))
