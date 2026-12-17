#!/usr/bin/python3
"""Build a standalone user-space ZIP from a clean source snapshot."""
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
def build(out,commit):
    assert re.fullmatch('[a-f0-9]{40}',commit)
    out.mkdir(parents=True,exist_ok=True)
    data={'app/'+f:(src/'app'/f).read_bytes() for f in update.FILES}
    for path in ('update.py','UPDATE-RU.md'):
        data[path]=(src/'update'/path).read_bytes()
    for f,flags in [('show',(False,)),('startup',(True,)),('disabled',(True,True))]:
        data[f+'.desktop']=desktop.entry(*flags).encode()
    data['BUILD.txt']=('AX101 Wi-Fi Tray\ntray=1.4.3\ncandidate=RC2\nrelease=AX101-WiFi-Tray-1.4.3-RC2\nparent=90471dd9748b62141bc6e5a5897f32f878971d3f\nbase=4e4c47d493c8103fc84bb3bcb5973c586d044774\ncommit='+commit+
                       '\ntarget=illumos-c893fd03ad\nscope=user-space only\nrequires=RUN216-RC3\n'+
                       'expected-installed-iwx='+update.PIN[update.MOD]+'\nexpected-installed-firmware='+update.PIN[update.FW]+'\n').encode()
    pack(out,'AX101-WiFi-Tray-1.4.3-RC2-Update',data)
if __name__=='__main__':
    build(Path(sys.argv[1]),sys.argv[2])
