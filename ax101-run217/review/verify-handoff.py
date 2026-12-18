"""Read-only cross-check of a trusted RUN217-RC4 ZIP. No extraction."""
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import PurePosixPath
from sys import argv
from zipfile import ZipFile
import json, re, shlex, ast

def require(ok, context):
    if not ok:
        raise SystemExit("FAILED " + str(context))

def sha(data):
    return sha256(data).hexdigest()

def opened(source):
    z=ZipFile(BytesIO(source) if isinstance(source,bytes) else source)
    require(len(set(z.namelist()))==len(z.namelist()),"duplicate name")
    for name in z.namelist():
        p=PurePosixPath(name)
        require(not p.is_absolute() and '..' not in p.parts and '\\' not in name, name)
    require(z.testzip() is None,"ZIP CRC")
    return z

def manifest(z,prefix=''):
    key=prefix+'SHA256SUMS'
    names=set()
    for row in z.read(key).decode().splitlines():
        digest,name=row.split('  ',1)
        path=prefix+name
        require(path not in names and digest==sha(z.read(path)),path)
        names.add(path)
    require(names=={i.filename for i in z.infolist() if not i.is_dir()}-{key},key)
    return len(names)

if len(argv)!=2:
    raise SystemExit("python3 -B verify-handoff.py PATH_TO_HANDOFF.zip")
kit=opened(argv[1])
release=opened(kit.read('AX101-RUN217-Complete-Release.zip'))
name='AX101-RUN217-Installer'
payload=release.read('AX101-RUN217-RC4-TL42-Installer.zip')
pkg=opened(payload)
print('Manifest entries',manifest(kit),manifest(release),manifest(pkg,name+'/'))
source=opened(release.read('Sources.zip'))
paths=set()
for row in kit.read('SOURCE-BLOBS.tsv').decode().splitlines():
    meta,path=row.split('\t')
    data=source.read(path)
    oid=sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    require(path not in paths and oid==meta.split()[2],path)
    paths.add(path)
require(paths=={i.filename for i in source.infolist() if not i.is_dir()},'Sources list')
print('Git blobs',len(paths))
for same in ('RUN217-STATE.md','ACTIONS.json','APPLICATION.json','ENGINEERING-RU.md','TEST-MATRIX-RU.md','HARDWARE-RU.md','REPORT-RU.md'):
    require(release.read(same)==kit.read(same),same)
for f in ('repro_scan_after_dhcp.py','repro_radio_watchdog.py'):
    require(source.read('ax101-run217/tests/'+f)==kit.read('TL22-TL23-review/'+f),f)
for path in ('app/manager.py','app/reach.py','app/widgets.py','app/controller.py','tests/tl42.py'):
    require('ax101-run217/'+path in paths,path)
for path in source.namelist():
    prefix='ax101-run217/review/TL39-42/'
    if path.startswith(prefix) and not path.endswith('/'):
        require(source.read(path)==kit.read('TL39-42-review/'+path[len(prefix):]),path)
require(source.read('ax101-run217/driver/run217.patch')==release.read('driver.patch'),'patch')
require(sha(kit.read('Recovery/TL14/'+name+'.zip'))=='763b1f758fb891d51c1e2e9de5c9365f6da68a36f0723259ce7614e6d0b7f7cb','TL14')
require(sha(kit.read('Recovery/RC2/'+name+'.zip'))=='ac5e76e78594e3460d492101b4d17cf913e6e259d28d768db28228417b7a234f','RC2')
require(sha(kit.read('Recovery/TL31/'+name+'.zip'))=='c0e3189bbe26b5b032b22936f4490b4b0e1dfc084fac44feb57dd53cf8ba1d8b','TL31 baseline')
logs=opened(kit.read('Logs.zip'))
ledger=json.loads(kit.read('ACTIONS.json'))
metadata=json.loads(logs.read('ci/actions.json'))
build=release.read('BUILD.txt')
require(build==pkg.read(name+'/BUILD.txt'),'BUILD')
b=dict(line.split('=',1) for line in build.decode().splitlines() if '=' in line)
app=json.loads(kit.read('APPLICATION.json'))
require(b['revision']=='TL39-TL42' and b['tray']=='1.4.9' and b['commit']==app['source']!=b['driver'],'revision')
require(b['driver']==ledger['source']==app['driver_source'],'origin')
require(sha(payload)==app['installer'] and sha(kit.read('TL42.diff'))==app['diff'],'package')
require(source.read('ax101-run217/tests/profile-check.py')==kit.read('TL31-review/profile-check.py'),'TL31')
for path in pkg.namelist():
    if path.startswith(name+'/app/'):
        require(pkg.read(path)==source.read('ax101-run217/'+path[len(name)+1:]),path)
require(b['run']==str(ledger['run_id'])==str(metadata['run_id']),'run')
require(ledger['conclusion']=='success' and ledger['attempt']==1,'conclusion')
require([j['id'] for j in ledger['jobs']]==[j['id'] for j in metadata['jobs']],'job')
trace=logs.read('ci/job-%d.log'%ledger['jobs'][0]['id'])
require(('AX101_CI '+b['run']+' attempt 1 head '+b['driver']).encode() in trace,'log')
index={a['id']:a for a in metadata['artifacts']}
require(len(index)==len(ledger['artifacts'])==4,'artifact count')
for a in ledger['artifacts']:
    ident=a['id']
    x=index[ident]
    raw=logs.read('ci/%d.zip'%ident)
    require('sha256:'+sha(raw)==x['digest']==a['sha256'],ident)
    require(x['workflow_run']['head_sha']==b['driver'] and x['expires_at']==a['expires_at'],ident)
    item=opened(raw)
    if a['name'].endswith('-Module'):
        require(item.read('iwx')==pkg.read(name+'/iwx')==logs.read('native/iwx'),'module')
    if a['name'].endswith('-Installer-for-review'):
        old=item.read(name+'.zip')
        require(old!=payload and sha(old)=='4f5a8f716f7402652b8ed6611c5bed58b160546bd90af22b45423da961f93f19','held installer')
        require(sha(old).encode() in item.read('INSTALL-RUN217.txt'),'old anchor')
        require(opened(old).read(name+'/iwx')==pkg.read(name+'/iwx'),'unchanged iwx')
require((b['driver'],b['run'],b['new-iwx'])==('e0ea34923388e30d878f81ea5b9d85fd8ee96e3c', '50342435105', '0e1b2377b6f879d9b167319c8378ce6592ece95c999a1285cc2b88946be11c79'),'fixed module provenance')
require(('APP_COMMIT='+repr(b['commit'])).encode() in pkg.read(name+'/update.py'),'app provenance')
require(sha(pkg.read(name+'/iwx'))==b['new-iwx']==app['iwx'],'iwx digest')
require(b['expected-installed-iwx']=='4f22cfd3b1f278b6b7847084ba46e7420720c93956088e280e0f411748cbbc3e','parent')
for cmd in ('INSTALL','ROLLBACK'):
    data=release.read(cmd+'-RUN217-RC4-TL42.txt')
    require(data==kit.read(cmd+'-RUN217-RC4-TL42.txt') and len(data.splitlines())==1,cmd)
cmd=release.read('INSTALL-RUN217-RC4-TL42.txt')
require(sha(payload).encode() in cmd and b'AX101-RUN217-RC4-TL42-Installer.zip' in cmd,'trust anchor')
words=shlex.split(cmd.decode('utf-8'))
require(len(words)==6 and words[:5]==['/usr/bin/python3','-ISB','-X','utf8','-c'],'bootstrap')
script=ast.parse(words[-1])
pins=[node.value.value for node in script.body if isinstance(node,ast.Assign)
      and len(node.targets)==1 and getattr(node.targets[0],'id',None)=='expected_sha256'
      and isinstance(node.value,ast.Constant)]
require(pins==[sha(payload)] and re.findall(r'[0-9a-f]{64}',words[-1])==pins,'only trusted digest')
require(release.read('ROLLBACK-RUN217-RC4-TL42.txt').splitlines()==[
    b'/usr/bin/python3 -IB -X utf8 /root/AX101-RUN217-RC4-TL42-Installer/pkg/update.py rollback admin'],'rollback target')
require(b['requires']=='RUN217-RC3+TL31' and b['parent']=='b27ccf28252da47834a0bb10434ce411d12c20ac','parent revision')
require(b['expected-installed-firmware']=='bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8','firmware')
require(b'_ax220_fault' in pkg.read(name+'/iwx') and b'RC4.148' in pkg.read(name+'/iwx'),'native RC4 tags')
print('RC4_ANCHOR=PASS',pins[0])
require(kit.read('AX101-RUN217-RC4-TL42-Installer.zip')==payload,'separate installer')
print('Source',b['commit'],'native',b['driver'],'native run',b['run'])
print('Installer',sha(payload))
print('HANDOFF_CROSSCHECK=PASS')
