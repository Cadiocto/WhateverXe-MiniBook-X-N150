from pathlib import Path
import ast, json, shutil, subprocess as sp, sys, tempfile, zipfile
# Usage: implementation directory, stock native ZIP, staged TL11 tree, C groups, DRM groups
impl,archive_path,staged,base,drm=(Path(x).resolve(strict=True) for x in sys.argv[1:])
if not __debug__: raise RuntimeError("Run without -O")
sys.path.insert(0,str(impl/'ci'))
from host_console import profile
def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise RuntimeError('invalid map accepted')
check={}
for n in ast.parse((impl/'native/prepare.py').read_text()).body:
    if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('private','loader','lkpi'):
        check[n.targets[0].id]=ast.literal_eval(n.value)
lkpi=Path('linuxkpi/obj64')
with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(archive_path) as archive:
    tmp=Path(td)
    stock=profile(tmp,'stock')
    paired=profile(tmp,'paired')
    assert set(check['private'])==paired.ENTRY and len(check['private'])==len(paired.ENTRY)
    assert set(check['lkpi'])==paired.LKPI
    for a in ('A0','A1'):
        for p,link in [('stock',stock),('paired',paired)]:
            root=tmp/p/a
            gen=root/'generated'/lkpi
            objects=root/'objects'/lkpi
            inv=root/'link-maps/invocations.jsonl'
            inv.parent.mkdir(parents=True)
            gen.mkdir(parents=True)
            objects.mkdir(parents=True)
            for path in [inv]+[d/m for d in (gen,objects) for m in ['linuxkpi.mapfile','private.mapfile']]:
                path.write_bytes(archive.read(str(path.relative_to(root.parent))))
            if p=='stock':
                link.lkpi_maps(root)
                print(a, 'preserved OI stock mapfiles and captured ld argv PASS')
            else:
                rejected(lambda: link.lkpi_maps(root))
            src=staged/a/'usr/src/uts/common/io/linuxkpi'
            script=gen/'gates.sh'
            shutil.copytree(src/'private.d',gen/'private.d')
            # Linux nm does not provide Solaris column layout. Preserve the actual generation pipeline.
            cmd='/usr/bin/nm -g "$OUT/linuxkpi"'
            code=(src/'gates.sh').read_text()
            assert code.count(cmd)==1
            script.write_text(code.replace(cmd,'cat "$OUT/nm"'))
            table=link.symbols(base/p/a/'linuxkpi.host.o')
            (gen/'nm').write_text(''.join(f'[1]|{row[0]}|{row[1]}|{row[2]}|GLOB|0|{"UNDEF" if row[5]=="UND" else row[5]}|{name}\n' for name,rows in table.items() for row in rows if row[3]=='GLOBAL'))
            if p=='paired':
                (gen/'private.d/npe.txt').write_text(''.join(s+'\t# TL11 paired Gate only\n' for s in check['lkpi']+check['loader']))
            for phase in ('private','exports'):
                sp.run(['sh',script,phase,gen],check=True)
            for m in ['linuxkpi.mapfile','private.mapfile']:
                shutil.copyfile(gen/m,objects/m)
            mods=root/'modules'
            mods.mkdir()
            for name in ('linuxkpi','drm_core','drm_helpers','drm_kms','headless','display'):
                d=base if name!='drm_core' else drm
                shutil.copyfile(d/p/a/(name+'.host.o'),mods/name)
            link.modules(mods)
            cases=0
            for name in ('linuxkpi.mapfile','private.mapfile'):
                path=gen/name
                old=path.read_text()
                selected=tuple(sorted(paired.ENTRY if name=='linuxkpi.mapfile' else paired.LKPI|set(check['loader'])))
                def bad(contents):
                    path.write_text(contents)
                    (objects/name).write_text(contents)
                    rejected(lambda: link.lkpi_maps(root))
                for sym in selected:
                    line='\t\t'+sym+'\t{ FLAGS = EXTERN };\n'
                    assert (line in old)==(p=='paired')
                    if p=='paired':
                        bad(old.replace(line,''))
                        bad(old.replace(line,line*2))
                        bad(old.replace(line,line.replace('EXTERN','DIRECT')))
                        cases+=3
                    else:
                        bad(old.replace('global:\n','global:\n'+line))
                        cases+=1
                if p=='paired':
                    bad(old.replace('global:', 'local:'))
                    cases+=1
                path.write_text(old)
                (objects/name).write_text(old+'\n')
                rejected(lambda: link.lkpi_maps(root))
                (objects/name).write_text(old)
                cases+=1
            rows=inv.read_text()
            for n in ('/linuxkpi/obj64/linuxkpi', '/i915n/headless64/i915n','/i915n/display64/i915n'):
                for mode in ('path','defs'):
                    records=[json.loads(line) for line in rows.splitlines()]
                    x,=[r for r in records if r['output'].endswith(n)]
                    if mode=='path':
                        x['argv']=[s.replace('/'+a+'/usr/src/uts/intel/linuxkpi/obj64/', '/foreign/usr/src/uts/intel/linuxkpi/obj64/') for s in x['argv']]
                    else:
                        x['argv'].remove('defs')
                    inv.write_text(''.join(json.dumps(r)+'\n' for r in records))
                    rejected(lambda: link.lkpi_maps(root))
                    cases+=1
            inv.write_text(rows)
            print(a, p, 'Linux symbol rows + Gate generator + stock argv shape, 6 module contracts PASS,',cases,'negative map controls')
