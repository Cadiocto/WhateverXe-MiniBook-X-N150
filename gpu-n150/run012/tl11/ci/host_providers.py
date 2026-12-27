"""Re-link the actual c893 object groups from 'integrate.sh full', Linux only."""
from pathlib import Path
import tempfile, subprocess as sp, shutil, sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'ci'))


def partial(out, *objects):
    sp.run(['ld','-r','-o',out,*objects],check=True)
    return out


def test(d):
    root=d/'gate/retire'
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        shutil.copyfile(HERE/'linkage.py',tmp/'linkage.py')
        (tmp/'profile.txt').write_text('paired\n')
        sys.path.insert(0,str(tmp))
        import linkage as l
        tables={
            'genunix':l.symbols(partial(tmp/'genunix',*(root/(n+'.o') for n in ('devcfg','driver','sunddi')))),
            'rootnex':l.symbols(partial(tmp/'rootnex',root/'rootnex.o',*sorted(root.glob('immu*.o')))),
            'npe':l.symbols(root/'npe.o'),
            'iommulib':l.symbols(root/'iommulib.o')
        }
        for owner,names in l.OWNERS.items():
            for n in sorted(names):
                actual=[k for k,t in tables.items() if any(r[5]!='UND' for r in t.get(n,()))]
                l.require(actual==[owner] and l.old.strong_func(tables[owner][n]),n)
                print(n,owner)
        l.require(l.imported(tables['npe'],'i_ddi_npe_offer_v1'),'npe offer')
        l.require(l.imported(tables['rootnex'],'i_ddi_npe_retire_pin_locked'),'retire pin')
        l.require(l.imported(tables['npe'],'i_ddi_npe_isolate_v1'),'npe isolate')
        for n in l.OWNERS['iommulib']:
            l.require(l.imported(tables['rootnex'],n),'rootnex -> '+n)
        for label in ('A0','A1'):
            src=d/'gate'/label/'linuxkpi/uts/common/io/linuxkpi/src'
            obj=partial(tmp/label,src/'lkpi_pci.o',src/'lkpi_dma.o')
            pci=l.symbols(src/'lkpi_pci.o')
            t=l.symbols(obj)
            l.private_refs(pci,l.ROOT)
            l.private_refs(t,l.LKPI)
            for name in l.ENTRY:
                l.require(l.old.strong_func(pci.get(name,set())) and
                          l.old.strong_func(t.get(name,set())),name)
            for missing in l.LKPI:
                try:
                    l.private_refs({k:v for k,v in t.items() if k!=missing},l.LKPI)
                except ValueError:
                    continue
                raise RuntimeError('missing import accepted '+missing)
            print(label,'PCI + DMA partial link, 4 imports, 4 entries and 4 missing-import controls')
        print('Linux object groups only. Full Gate and target ELF require the native runner.')


if __name__=='__main__':
    test(Path(sys.argv[1]).resolve())
