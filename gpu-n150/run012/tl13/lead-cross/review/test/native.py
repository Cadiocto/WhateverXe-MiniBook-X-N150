#!/usr/bin/env python3
"""Read archived outputs only. Linux x86_64, no installation and no hardware."""
import sys, tempfile, hashlib, json, zipfile, subprocess
from pathlib import Path
if not __debug__:
    raise SystemExit("Assertions required")
root,art=map(lambda a:Path(a).resolve(),sys.argv[1:])
base=root/'gpu-n150/run012'
sys.path.insert(0,str(base/'tl13/native'))
import audit
from audit import rv
index=json.loads(Path(__file__).with_name('actions.json').read_text())
sha=lambda b:hashlib.sha256(b).hexdigest()
archive={}
for rid,run in index.items():
    if rid not in ('52351992402','52372273115','52340382381','52342118296','52354138282'):
        continue
    for row in run['artifacts']:
        path=art/rid/(str(row['id'])+'.zip')
        assert path.stat().st_size==row['size_in_bytes']
        assert 'sha256:'+sha(path.read_bytes())==row['digest']
        with zipfile.ZipFile(path) as z:
            assert not z.testzip() and len(set(z.namelist()))==len(z.namelist())
            print(rid,row['id'],len(z.namelist()),'SHA256 CRC OK')
        archive[row['id']]=path
with tempfile.TemporaryDirectory() as tmp:
    for profile,e,n in [('paired',18076437872,18076398641),('stock',18081791946,18082985296)]:
        with zipfile.ZipFile(archive[e]) as ev, zipfile.ZipFile(archive[n]) as native:
            read=lambda f,k:json.loads(f.read(k))
            meta=read(native,'TARGET.json')
            manifest=read(ev,'tl11-manifest.json')
            assert manifest['head']==audit.HEAD
            assert meta['profile']==profile and meta['hardware_tested'] is False
            archived=read(ev,'profile.json')['inputs']
            current={line.split()[0]:line.split()[2] for line in (base/'tl11/trees.txt').read_text().splitlines()}
            print(profile,'trees #12',archived,'changed in reviewed revision',sorted(k for k in current if current[k]!=archived[k]))
            files={}
            def add(name,key,prefix,digest):
                data=native.read(key)
                assert sha(data)==digest
                rv.inspect_elf(data,name)
                files['profiles/'+profile+'/'+prefix+'/'+name+'.elf']=data
            for name in rv.PROVIDERS:
                add(name,'shared/sdk/providers/'+name,'providers',meta['providers'][name]['sha256'])
            for label in rv.LABELS:
                for name in rv.MODULES:
                    digest=meta['modules'][label][name]
                    assert read(ev,'a01-static-review/'+label+'-'+name+'.json')['sha256']==digest
                    add(name,label+'/modules/'+name,label,digest)
            report=audit.inspect(Path(tmp)/'static.elf',profile,files,native)
            print(profile,report['elf'],'ELF, vgatext_npe_check3',report['console_symbols'],'named imports',report['named_imports'])
            for label,result in sorted(report['headless_probe'].items()):
                print(profile,label,result['module_sha256'], 'Gen12 rejection in object and linked module before private_prepare')
    with zipfile.ZipFile(archive[18081254906]) as z:
        print('Linux #25 input',*z.read('input').decode().split())
        for label in rv.LABELS:
            for log in ('words','halt','poststop'):
                print(label,log,z.read(label+'-'+log+'.log').decode().strip().splitlines()[-1])
    sp=lambda args:subprocess.run([sys.executable,'-IB',*args],check=True)
    sys.stdout.flush()
    sp([base/'tl13/iris/replay.py',archive[18069177471],archive[18070500841],tmp])
    sp([base/'tl13/iris/test_indirect.py',Path(tmp)/'new'])
    print('Independent static subset. No new firmware, VM, kernel or hardware run.')
