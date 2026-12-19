"""R11-N01 never qualified. Recompute the useful independent evidence."""
from pathlib import Path
import json,sys,tarfile
import inspect11,client11
from git11 import sha,read,require
from input11 import SUN


def n01(ev):
    client=(ev/'r10-1-client.log').read_text()
    report=read(ev/'native11.json')
    meta=read(ev/'r10-session.json')
    require(read(ev/'request.json')['stage']=='R11-N01' and not meta['runs'] and
            'ValueError: restart' in (ev/'inspection.log').read_text() and
            'premature exit 1' in (ev/'r10-session.log').read_text() and
            client.endswith('failed 112 glGetError()==GL_NO_ERROR && rgb[i]==c\n') and
            'INPUT shift caps groups PASS' in client and 'RENDERER=softpipe' in client and
            'XGetImage magenta PASS' not in client and not (ev/'mate11-1.json').exists(),'failure boundary')
    require('fatal error: sys/usb/clients/hid/hid.h' in (ev/'native11.log').read_text(errors='replace')
            and set(report['blocked'])=={'kbd_drv.so'} and report['features']['CONFIG_HAL']
            and report['vuid_source']==SUN,'keyboard and mouse')
    require(sha(ev/'chuwi11.tar.xz')==report['archive'],'partial inventory')
    with tarfile.open(ev/'chuwi11.tar.xz','r|xz') as t:
        checked=set()
        for m in t:
            require(m.isfile() and m.name not in checked and not m.mode&0o6000,'format')
            data=t.extractfile(m).read()
            require(inspect11.sha(data)==report['files'][m.name]['sha256'],'partial file')
            checked.add(m.name)
    require(checked==set(report['files']) and len(checked)==311,'incomplete file set')
    present=client11.events(client)
    return dict(native_files=len(checked),archive=report['archive'],loader=inspect11.p.validate(report),
                present=present,mouse_source=SUN,keyboard='missing hid.h',server='first only',
                complete_sessions=0,mate='NOT TESTED',qualification='FAIL')


if __name__=='__main__':print(json.dumps(n01(Path(sys.argv[1])),indent=2,sort_keys=True))
