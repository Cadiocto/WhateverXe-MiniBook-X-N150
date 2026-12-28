"""Re-link the actual c893 object groups from 'integrate.sh full', Linux only."""
from pathlib import Path
import tempfile, subprocess as sp, shutil, sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'ci'))


def partial(out, *objects):
    sp.run(['ld','-r','-o',out,*objects],check=True)
    return out


def test(d,console):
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
        if console is not None:
            tables['vgatext']=l.symbols(console)
            l.console(tables['vgatext'])
            for name in l.CONSOLE|{'npe_display_isolate'}:
                try:
                    l.console({k:v for k,v in tables['vgatext'].items() if k!=name})
                except ValueError:
                    continue
                raise RuntimeError('missing console import accepted '+name)
            print('vgatext imports and missing-import controls',len(l.CONSOLE)+1)
        for owner,names in l.OWNERS.items():
            if owner=='vgatext' and console is None:
                print('Console object not supplied for partial link. Native profile always verifies it.')
                continue
            for n in sorted(names):
                actual=[k for k,t in tables.items() if any(r[5]!='UND' for r in t.get(n,()))]
                l.require(actual==[owner] and l.old.strong_func(tables[owner][n]),n)
                print(n,owner)
        l.nexus_imports(tables)
        controls=0
        for consumer,names in l.NEXUS_IMPORTS.items():
            for name in names:
                reduced={k:v for k,v in tables[consumer].items() if k!=name}
                try:
                    l.nexus_imports({**tables,consumer:reduced})
                except ValueError:
                    controls+=1
                    continue
                raise RuntimeError('missing nexus import accepted '+name)
        l.require(controls==6,'NPE and rootnex private import coverage')
        print('npe and rootnex 6 imports and 6 missing-import controls')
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
            print(label,f'PCI + DMA partial link, {len(l.LKPI)} imports, {len(l.ENTRY)} entries and {len(l.LKPI)} missing-import controls')
        print('Linux object groups only. Full Gate and target ELF require the native runner.')


if __name__=='__main__':
    test(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None)
