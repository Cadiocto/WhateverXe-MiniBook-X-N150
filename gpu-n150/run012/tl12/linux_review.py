# SPDX-License-Identifier: MIT
"""Offline Linux artifact review. Run at repo root with RUN_DIRECTORY and STAGED_TREE."""
from pathlib import Path
import hashlib,sys,re,json,subprocess,zipfile,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tl11/package'))
import review as rv
if not __debug__:
    raise RuntimeError("assertions required")
d,staged=map(Path,sys.argv[1:])
x=rv.obj((d/'artifacts.json').read_bytes())['artifacts']
assert len(x)==1
meta=x[0]
assert meta['name']=='TL11-Linux-'+d.name+'-1'
z=d/(str(int(meta['id']))+'.zip')
with tempfile.TemporaryDirectory() as work:
    a=Path(work)
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    assert z.stat().st_size==meta['size_in_bytes'] and 'sha256:'+digest(z)==meta['digest']
    with zipfile.ZipFile(z) as archive:
        for name in rv.inventory(archive):
            out=a/name
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(rv.read(archive,name))
    head,parent=(a/'input').read_text().splitlines()
    assert meta['workflow_run']['head_sha']==head and meta['workflow_run']['id']==int(d.name)
    def git(*args):
        return subprocess.check_output(['git',*args]).decode().strip()
    assert git('rev-parse',head+'^')==parent
    assert git('show',head+':gpu-n150/run012/tl11/linux/request.txt')==parent
    assert git('diff','--name-only',parent,head)=='gpu-n150/run012/tl11/linux/request.txt'
    print(meta['name'],meta['id'],meta['digest'])
    print(head,parent)
    def sums(p,root=None):
        rows={}
        for line in p.read_text().splitlines():
            h,f=line.split('  ')
            assert f not in rows and '..' not in Path(f).parts and not f.startswith('/') and re.fullmatch('[a-f0-9]{64}',h)
            if root:assert h==digest((a if f=='profile.json' else root)/f),f
            rows[f]=h
        return rows
    inputs=sums(a/'inputs.sha256',staged)
    trees={x:z for x,y,z in (line.split() for line in git('show',head+':gpu-n150/run012/tl11/trees.txt').splitlines())}
    assert json.loads((a/'profile.json').read_bytes())['inputs']==trees
    print('Verified',len(inputs),'inputs by digest, including profile.json')
    for label,n in [('A0',546),('A1',560)]:
        rows=sums(a/(label+'.sha256'),staged/label)
        assert rows=={k[3:]:v for k,v in inputs.items() if k.startswith(label+'/')}
        print(label,trees[label],len(rows),'source files')
        for profile in ('paired','stock'):
            path=a/(profile+'-'+label)
            assert len(sums(path/'objects.sha256'))==n
            assert len(list(path.glob('*.map')))==len(list(path.glob('*.nm')))==7
            print(profile,label,n,'unique object hash records, 7 maps and nm reports')
            kpi=(path/'linuxkpi.nm').read_text().splitlines()
            undefined={row.split()[-1] for row in kpi if row.split()[:1]==['U']}
            assert 'memcmp' not in undefined and (profile=='stock' or 'bcmp' in undefined)
            print(profile,label,'DDI comparator checked')
            for role in ('linuxkpi','headless','display'):
                names=[tuple(x.split()[-2:]) for x in (path/(role+'.nm')).read_text().splitlines() if x.strip() and x.split()[-1] in {'lkpi_npe_probe_owner','lkpi_npe_probe_check3','lkpi_npe_snapshot_v1','lkpi_npe_receipt_v1','i915n_check3_reserve'}]
                expected={'linuxkpi':[('T','lkpi_npe_probe_check3'),('T','lkpi_npe_snapshot_v1'),('T','lkpi_npe_receipt_v1'),('T','lkpi_npe_probe_owner')], 'headless':[('T','i915n_check3_reserve'),('U','lkpi_npe_probe_owner'),('U','lkpi_npe_snapshot_v1')],'display':[('T','i915n_check3_reserve')]}[role] if profile=='paired' else []
                assert sorted(names)==sorted(expected),(role,names)
                if names:print(role,', '.join(' '.join(t) for t in names))
        for k in ('contract','irq','words','consumed','halt','poststop','private','cancel'):
            p=a/(label+'-'+k+'.log')
            assert p.stat().st_size>0
            print(k,p.read_text().strip().splitlines()[-1])
    print('Host compilation only. Object records are inventories. ELF bodies not published here. No hardware run.')
