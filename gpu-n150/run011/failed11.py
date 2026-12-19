"""R11-N01 never qualified. Recompute the useful independent evidence."""
from pathlib import Path
import json,sys,tarfile
import inspect11,client11,paths11,ddx11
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
    edits=read(Path(__file__).resolve().parents[1]/'evidence/run011/N01-paths.json')
    require(set(edits)==set(report['objects']),'path list')
    with tarfile.open(ev/'chuwi11.tar.xz','r|xz') as t:
        checked=set()
        symbols={}
        for m in t:
            require(m.isfile() and m.name not in checked and not m.mode&0o6000,'format')
            data=t.extractfile(m).read()
            require(inspect11.sha(data)==report['files'][m.name]['sha256'],'partial file')
            if m.name in ('bin/Xorg',ddx11.p.INPUT+'mouse_drv.so'):
                symbols[m.name]=ddx11.symbols(data)
            if m.name in edits:
                require(edits[m.name]==dict(before=report['files'][m.name]['sha256'],
                        changes=paths11.locations(data,paths11.OLD)),'N01 path locations')
            checked.add(m.name)
    require(checked==set(report['files']) and len(checked)==311,'incomplete file set')
    refs=ddx11.compare('mouse_drv.so',symbols[ddx11.p.INPUT+'mouse_drv.so'],symbols['bin/Xorg'],
                       report['files']['bin/Xorg']['dynamic']['resolution'])
    require({'mouse_drv.so':refs}==read(Path(__file__).resolve().parents[1]/'evidence/run011/N01-input.json'),
            'N01 mouse imports')
    present=client11.events(client)
    return dict(native_files=len(checked),archive=report['archive'],loader=inspect11.p.validate(report,target=inspect11.p.HISTORICAL),
                present=present,mouse_source=SUN,keyboard='missing hid.h',server='first only',
                complete_sessions=0,mate='NOT TESTED',qualification='FAIL')


if __name__=='__main__':print(json.dumps(n01(Path(sys.argv[1])),indent=2,sort_keys=True))
