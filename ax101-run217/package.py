#!/usr/bin/python3
"""Build a standalone AX101 ZIP from a clean source snapshot."""
import sys,hashlib,zipfile,re
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path[:0]=[str(src/'app'),str(src/'update')]
import desktop,update
def pack(out,name,data):
    manifest=''.join(hashlib.sha256(data[f]).hexdigest()+'  '+f+'\n' for f in sorted(data))
    with zipfile.ZipFile(out/(name+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f,b in sorted(dict(data,SHA256SUMS=manifest.encode()).items()):
            e=zipfile.ZipInfo(name+'/'+f,(2026,12,19,0,0,0))
            e.create_system=3
            e.external_attr=0o100644<<16
            z.writestr(e,b,zipfile.ZIP_DEFLATED,compresslevel=9)
def build(out,commit,module,driver,run):
    assert re.fullmatch('[a-f0-9]{40}',commit)
    out.mkdir(parents=True,exist_ok=True)
    data={'app/'+f:(src/'app'/f).read_bytes() for f in update.FILES}
    for path in ('update.py','UPDATE-RU.md','start.py'):
        data[path]=(src/'update'/path).read_bytes()
    data['iwx']=module.read_bytes()
    assert data['iwx'][:6]==b'\x7fELF\x02\x01' and b'_ax217_action' in data['iwx']
    if ((driver,run,update.sha(data['iwx']))!=update.NATIVE_RC4 or commit==driver or not re.fullmatch('[1-9][0-9]{0,18}',run)
            or not all(tag in data['iwx'] for tag in
                (b'_ax218_health',b'_ax219_join',b'_ax220_fault',b'RC4.148 ax216'))):
        raise ValueError('RC5 requires current driver and matching provenance')
    marker=b'APP_COMMIT=None'
    if data['update.py'].count(marker)!=1:
        raise ValueError('bad updater template')
    data['update.py']=data['update.py'].replace(marker,b'APP_COMMIT='+repr(commit).encode('ascii'))
    data['BUILD.txt']=('AX101 RUN217-RC5-TL72\nrevision=TL71-TL72\ntray=1.4.19\ninstaller=RUN217-RC5-TL72\nrelease=AX101-RUN217-Installer\n'
        'parent=bb4d5345aa027d2e3df2e86754df5f09aec0dbbe\ncommit='+commit+
        '\ndriver='+driver+'\nrun='+run+'\ntarget=illumos-c893fd03ad\n'
        'requires=RUN217-RC4-TL42\nnew-iwx='+update.sha(data['iwx'])+
        '\nexpected-installed-iwx='+update.PIN[update.MOD]+'\nexpected-installed-firmware='+update.PIN[update.FW]+'\n').encode()
    pack(out,'AX101-RUN217-Installer',data)
    digest=hashlib.sha256((out/'AX101-RUN217-Installer.zip').read_bytes()).hexdigest()
    (out/'INSTALL-RUN217.txt').write_text(command(digest)+'\n',encoding='utf-8')

def command(digest):
    """External trust anchor. Never load a script from the incoming ZIP before verification."""
    if not re.fullmatch('[a-f0-9]{64}',digest):
        raise ValueError('digest')
    code=('import os,stat,sys,pwd,hashlib,zipfile,io;'
          'os.getuid()==os.geteuid()==0 or sys.exit("STOP root");'
          'h=pwd.getpwnam("admin").pw_dir;'
          'p=[d+"/AX101-RUN217-RC5-TL72-Installer.zip" for d in ("/var/tmp",h+"/Downloads",h+"/Загрузки",h) if os.path.lexists(d+"/AX101-RUN217-RC5-TL72-Installer.zip")];'
          'len(p)==1 or sys.exit("STOP: expected one AX101-RUN217-RC5-TL72-Installer.zip in Downloads, home or /var/tmp");'
          'f=os.open(p[0],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK);'
          's=os.fstat(f);'
          'stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=1048576 or sys.exit("STOP ZIP");'
          'r=os.fdopen(f,"rb");verified_zip=r.read(1048577);r.close();'
          'expected_sha256="'+digest+'";'
          'hashlib.sha256(verified_zip).hexdigest()==expected_sha256 or sys.exit("STOP SHA256");'
          'exec(zipfile.ZipFile(io.BytesIO(verified_zip)).read("AX101-RUN217-Installer/start.py"))')
    return "/usr/bin/python3 -ISB -X utf8 -c '"+code+"'"

if __name__=='__main__':
    m=Path(sys.argv[3])
    pins=(m.parent/'SHA256SUMS').read_text().splitlines()
    if [v for v in pins if v.endswith('  '+m.name)]!=[update.sha(m.read_bytes())+'  '+m.name]:
        raise ValueError('unverified module')
    build(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),sys.argv[4],sys.argv[5])
