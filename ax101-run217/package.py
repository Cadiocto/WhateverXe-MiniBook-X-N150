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
            e=zipfile.ZipInfo(name+'/'+f,(2026,12,17,0,0,0))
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
    assert b'_ax218_health' in data['iwx'] and b'RC3.146 ax216' in data['iwx']
    if (driver,run,update.sha(data['iwx']))!=update.NATIVE_RC3:
        raise ValueError('TL31 requires the reviewed RC3 binary and provenance')
    data['BUILD.txt']=('AX101 RUN217-RC3-TL31\nrevision=TL31\ntray=1.4.7\ninstaller=RUN217-RC3\nrelease=AX101-RUN217-Installer\n'
        'parent=49cf4bb3d0e2477ac54a67d825f559409a6dcec9\ncommit='+commit+
        '\ndriver='+driver+'\nrun='+run+'\ntarget=illumos-c893fd03ad\n'
        'requires=RUN217-RC2+TL22-TL23\nnew-iwx='+update.sha(data['iwx'])+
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
          'p=[d+"/AX101-RUN217-Installer.zip" for d in ("/var/tmp",h+"/Downloads",h+"/Загрузки",h) if os.path.lexists(d+"/AX101-RUN217-Installer.zip")];'
          'len(p)==1 or sys.exit("STOP: expected one AX101-RUN217-Installer.zip in Downloads, home or /var/tmp");'
          'f=os.open(p[0],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK);'
          's=os.fstat(f);'
          'stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=1048576 or sys.exit("STOP ZIP");'
          'r=os.fdopen(f,"rb");verified_zip=r.read(1048577);r.close();'
          'expected_sha256="'+digest+'";'
          'hashlib.sha256(verified_zip).hexdigest()==expected_sha256 or sys.exit("STOP SHA256");'
          'exec(zipfile.ZipFile(io.BytesIO(verified_zip)).read("AX101-RUN217-Installer/start.py"))')
    return "/usr/bin/python3 -ISB -X utf8 -c '"+code+"'"

if __name__=='__main__':
    build(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),sys.argv[4],sys.argv[5])
