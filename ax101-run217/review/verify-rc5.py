"""Check an extracted RC5 handoff without importing the payload or using a network."""
import hashlib, json, re, sys, stat, zipfile, os
from pathlib import Path, PurePosixPath
if not __debug__ or os.getuid()==0:
    raise SystemExit('Run unprivileged with assertions')
k=Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()
def manifest(raw):
    out={}
    for line in raw.decode().splitlines():
        h,p=line.split('  ',1)
        assert p not in out and re.fullmatch('[a-f0-9]{64}',h)
        out[p]=h
    return out
def checked(path):
    z=zipfile.ZipFile(path)
    assert z.testzip() is None
    names=set()
    for e in z.infolist():
        n=e.filename
        assert (n not in names and not n.startswith('/') and '\\' not in n and
                '..' not in PurePosixPath(n).parts and not stat.S_ISLNK(e.external_attr>>16)),n
        names.add(n)
    return z
def file(name):
    return (k/name).read_bytes()
want=manifest(file('SHA256SUMS'))
assert not any(p.is_symlink() for p in k.rglob('*'))
actual={p.relative_to(k).as_posix() for p in k.rglob('*') if p.is_file()}
assert set(want)==actual-{'SHA256SUMS'},sorted((set(want)^actual)-{'SHA256SUMS'})
for p,h in want.items():
    assert sha(file(p))==h,p
assert want['AX101-RUN217-RC5-TEAMLEAD-REVIEW-HOLD.zip']=='829ad2172b46b3792b9057e35490cf13340cfc63da005a595c47a16e401915ab'
assert want['AX101-RUN217-RC5-TL52-TEAMLEAD-REVIEW-HOLD.zip']=='69893aa77dbd341817634ce5e1119dfbc4f1300a4e458b339ae6db4d3c7c69cc'
assert want['AX101-RUN217-RC5-TL55-TEAMLEAD-REVIEW-HOLD.zip']=='24f74ed2c323e2b11dbcac268cf8589e0ebe149af1afe2d03dd5773bfac18a31'
assert want['AX101-RUN217-RC5-TL56-TL57-AGENT.zip']=='736f0dd6a9df9975a21bbce058d521a53dbe5ec381b344017a79409203ddcf84'
assert want['AX101-RUN217-RC5-TL57-TEAMLEAD-REVIEW-HOLD.zip']=='992a511d3f1115cf0be7946c3da62fbb76192892d34bd993f01bdb9d7a2cd0cb'
assert want['AX101-RUN217-RC5-TL60-TEAMLEAD-REVIEW-HOLD.zip']=='d07e30ceca9c3251caac85bacac554bb398538ffd665f3c29873449909a31752'
assert want['AX101-TL63-TL64-AGENT-RU.zip']=='5702f0e9e72ea4d259409738f25014f218ff3a4bd3073f642a905fd68d6a35b4'
assert want['Recovery/TL62/AX101-RUN217-RC5-TL62-Installer.zip']=='43aa3e459da3ba60d3131db1a06bd81af91cd0cd4500cbfeb47a9b9de58ee392'
assert want['AX101-TL64-HOLD-TL65-TL66.zip']=='783df3da77d7fb16a19aeb6bb2535c9a1f70d313d7282ce6e230a72692793388'
assert want['Recovery/TL64/AX101-RUN217-RC5-TL64-Installer.zip']=='044a275cd1c5af5fd56284a765986a3efa3fe9b7da28b60b5c5c86e895af3df8'
assert want['AX101-TL66-FULL-REVIEW-TL67-TL70.zip']=='b3fff0af4a8dc1e0666f6c88fa950cc5c1b81d56387d5ee3b71c884f5dbd7d85'
assert want['Recovery/TL66/AX101-RUN217-RC5-TL66-Installer.zip']=='b502be3acdab08b1d7e5158161906195045cd291dd8c8a2526fd35a7542345ba'
assert want['AX101-TL70-HOLD-TL71-TL72.zip']=='15ae260d6ca9d0d4f3c6972794561b464cdb64ed13164c4b765616eb573f19f2'
assert want['Recovery/TL70/AX101-RUN217-RC5-TL70-Installer.zip']=='a62bc25130535db7114efb7a0ac0d2053dad2d14a3e0a89e614da3a7ef468fec'
assert want['Recovery/TL72/AX101-RUN217-RC5-TL72-Installer.zip']=='d7f2ac273b94b4c2915e96e6513678ac6410985f1ecb0a76826e60a654e4a855'
assert want['Recovery/TL74/AX101-RUN217-RC5-TL74-Installer.zip']=='1719f49e57b55c7255dcbb23dff55fbb86115bb4805e642bc2d901c4bd17400a'
assert want['AX101-TL72-DHCP-SYSTEMS.zip']=='70664312c84d96cce8e4578ee37979166b07ebf6ce0de69996506ba616218497'
print('FILES=PASS',len(want))
info=dict(l.split('=',1) for l in file('BUILD.txt').decode().splitlines()[1:])
assert info['driver']=='e0ea34923388e30d878f81ea5b9d85fd8ee96e3c' and info['run']=='50342435105'
assert info['tray']=='1.4.21' and info['revision']=='TL75-TL76'
assert info['parent']=='bb4d5345aa027d2e3df2e86754df5f09aec0dbbe'
assert info['requires']=='RUN217-RC4-TL42' and info['installer']=='RUN217-RC5-TL76'
parent='Recovery/TL42/AX101-RUN217-Installer.zip'
assert want[parent]=='bccdca14aa471db9e20437c687fca08c1ba60f99e46c6bbd4e0c743cca8f4da5'
name='AX101-RUN217-RC5-TL76-Installer.zip'
prefix='AX101-RUN217-Installer/'
with checked(k/'Sources.zip') as src,checked(k/name) as pack,checked(k/parent) as prev:
    assert src.comment.decode()==info['commit']
    objs={}
    for line in file('SOURCE-BLOBS.tsv').decode().splitlines():
        mode,kind,oid,p=line.split(None,3)
        assert kind=='blob' and p not in objs and mode in ('100644','100755')
        objs[p]=oid
        b=src.read(p)
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid,p
        assert bool(src.getinfo(p).external_attr>>16&0o111)==(mode=='100755'),p
    assert {n for n in src.namelist() if not n.endswith('/')}==set(objs)
    assert src.read('ax101-run217/driver/run217.patch')==file('driver.patch')
    assert src.read('RUN217-STATE.md')==file('RUN217-STATE.md')
    for f in ('methods.py','matrix.py','replay-tl72.sh','replay-tl70.sh','replay-tl66.sh','replay-tl64.sh','replay-tl62.sh','replay-tl60.sh','repeat-all.sh','replay-tl57.sh','replay-tl55.sh','process-tl52.py','replay-tl52.sh','validate-rc5.py','paired-rc5.sh','loopback-only.py','guard-rc5.sh','compare-rc5.py','check-abi.py','replay-rc5.sh','extra-rc5.sh','gui-tests.sh','package-tests.sh','verify-rc5.py'):
        assert src.read('ax101-run217/review/'+f)==file(f),f
    for f in ('rc5-abi.py','rc5-package.py','rc5-negative.py','negative5.sh','guest-check.sh','rc4-loopback.py'):
        assert src.read('ax101-run217/review/Controls/'+f)==file('Controls/'+f)
    print('GIT_BLOBS=PASS',len(objs),info['commit'])
    for z in (pack,prev):
        sums=manifest(z.read(prefix+'SHA256SUMS'))
        assert {prefix+p for p in sums}|{prefix+'SHA256SUMS'}==set(z.namelist())
        for f,h in sums.items():
            assert sha(z.read(prefix+f))==h,f
    paths=[n for n in sums if n.startswith('app/')]
    assert len(paths)==12
    for path in paths:
        assert pack.read(prefix+path)==src.read('ax101-run217/'+path)
    assert pack.read(prefix+'BUILD.txt')==file('BUILD.txt')
    for f in ('start.py','UPDATE-RU.md','update.py'):
        data=src.read('ax101-run217/update/'+f)
        if f=='update.py':
            data=data.replace(b'APP_COMMIT=None',b'APP_COMMIT='+repr(info['commit']).encode('ascii'))
        assert data==pack.read(prefix+f)
    assert file('UPDATE-RU.md')==pack.read(prefix+'UPDATE-RU.md')
    assert prev.read(prefix+'iwx')==pack.read(prefix+'iwx')
    assert sha(pack.read(prefix+'iwx'))==info['new-iwx']==info['expected-installed-iwx']=='0e1b2377b6f879d9b167319c8378ce6592ece95c999a1285cc2b88946be11c79'
    assert info['expected-installed-firmware']=='bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8'
    print('PAYLOAD=PASS 12 app files, bootstrap, updater, iwx, parent, FW pin')
inst=file('INSTALL.txt').decode()
assert inst.count('\n')==1 and inst.endswith('\n') and name in inst and inst.count(want[name])==1
assert inst.index('hashlib.sha256(verified_zip)')<inst.index('exec(zipfile.ZipFile')
assert file('ROLLBACK.txt')==b'/usr/bin/python3 -IB -X utf8 /root/AX101-RUN217-RC5-TL76-Installer/pkg/update.py rollback admin\n'
print('INSTALL_AND_ROLLBACK=PASS',want[name])
with checked(k/'Logs.zip') as logs:
    assert sha(logs.read('native/iwx'))==info['new-iwx']
    meta=json.loads(file('ACTIONS.json'))
    assert meta['run_id']==50342435105 and meta['attempt']==1 and meta['jobs'][0]['id']==155298262936
    assert meta['source']==info['driver'] and meta['conclusion']=='success'
    for a in json.loads(logs.read('ci/actions.json'))['artifacts']:
        assert 'sha256:'+sha(logs.read('ci/'+str(a['id'])+'.zip'))==a['digest']
if (k/'Screenshots.zip').exists():
    with checked(k/'Screenshots.zip') as z:
        png=[n for n in z.namelist() if n.endswith('.png')]
        assert len(png)==130 and sum(n.endswith('rc5-mixed.png') for n in png)==4
        for n in png:
            assert z.read(n).startswith(b'\x89PNG\r\n\x1a\n')
        print('GTK=PASS',len(png))
print('RC5_VERIFY=PASS')
