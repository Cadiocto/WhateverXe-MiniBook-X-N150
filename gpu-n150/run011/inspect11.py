"""Re-run VM acceptance, independently inspect staged payload and event order."""
from pathlib import Path
import json,sys,tarfile,traceback
import profiles11 as p,client11,hid11,input11,paths11
sys.path.insert(0,str(p.HERE.parent/'run010'))
import inspect10
from profiles11 import require
from ips11 import sha,DESKTOP
from desktop11 import readiness

FILE='review11.json'


RULES='16337bbd2a094b2a46304f36f9e36c528d1822fb973febdca59b9c90139d40fd'


def input_proof(report):
    require(not report['blocked'] and report['features']['CONFIG_HAL'] and
            set(p.DDX)<=set(report['abi']) and report.get('vuid_source')==input11.SUN,'DDX pair')
    require(report.get('hid_build_input')==hid11.PINS and
            any('/include/xorg/'+hid11.HID in line for line in report.get('kbd_deps',[])),
            'private HID input')
    require(report['files'][p.XKB+'rules/base']['sha256']==RULES,'base rules')


def audit(ev,out):
    base=inspect10.audit(ev)
    report=json.loads((ev/'native11.json').read_text())
    require(all(report['features'][k] for k in ('PRESENT','GLAMOR','GLAMOR_HAS_GBM','GLXEXT','DRI3')),
            'native server features')
    resolved=p.validate(report)
    input_proof(report)
    require(report['full_xkb']==inspect10.full10.validate(ev,'native')==base['full'],'target XKB')
    require(set(report['path_edits'])==set(report['objects']),'path inventory')
    arc=out/'chuwi11.tar.xz'
    require(sha(arc.read_bytes())==report['archive'] and
            p.LIMIT in (out/'HOLD.txt').read_text(encoding='utf-8'),'archive')
    for comp,notes in report['licenses'].items():
        require(notes and all(sha((ev/'licenses11'/comp/k).read_bytes())==v for k,v in notes.items()),'licence')
    with tarfile.open(arc) as t:
        checked=set()
        for m in t:
            require(m.isfile() and m.name not in checked and not m.mode&0o6000,'artifact type')
            row=report['files'][m.name]
            data=t.extractfile(m).read()
            require(row['bytes']==m.size and sha(data)==row['sha256'] and
                    row['component'] in report['licenses'],'artifact entry')
            if m.name.startswith('lib/xorg/modules/'):
                n=Path(m.name).name
                require(p.module9.record(n,data,p.DDX.get(n))==report['abi'][n],'ABI proof')
            if row['arch']=='amd64':
                paths11.verify(data,report['path_edits'][m.name])
                require(data[:6]==b'\x7fELF\x02\x01' and data[18:20]==b'\x3e\x00','ELF')
            checked.add(m.name)
        require(checked==set(report['files']),'archive list')
    sessions=[]
    mate=[]
    for i in (1,2):
        sessions.append(client11.raster((ev/f'r10-{i}-client.log').read_text()))
        d=json.loads((ev/f'mate11-{i}.json').read_text())
        require(d['result'] in ('PASS','BLOCKED') and d['cleanup']!='FAIL' and
                d['uid']>0 and (ev/f'mate11-{i}.log').is_file(),'desktop outcome')
        if d['result']=='PASS':
            readiness(d['programs'])
            require(d['rc']==0 and d['cleanup']=='PASS' and not d['group_remaining']
                    and 'MATE clean exit' in (ev/f'mate11-{i}.log').read_text(errors='replace'),'desktop')
        mate.append(d['result'])
    return dict(scope='PROFILES',status='OFFLINE ONLY',hardware='NOT TESTED',base=base,
                sha256=report['archive'],files=len(checked),resolved=resolved,sessions=sessions,
                mate=mate,input_blockers=report['blocked'],features=report['features'])


def validated(ev,out):
    try:
        return (audit(ev,out)==json.loads((ev/FILE).read_text())==json.loads((out/FILE).read_text())
                and (ev/FILE).read_bytes()==(out/FILE).read_bytes())
    except Exception:
        traceback.print_exc()
        return False


if __name__=='__main__':
    ev,out=Path('evidence'),Path('outputs')
    summary=audit(ev,out)
    (ev/FILE).write_text(json.dumps(summary,indent=2)+'\n')
    (out/FILE).write_bytes((ev/FILE).read_bytes())
    print('native',summary['files'],'staged only, MATE',summary['mate'],'Present',summary['sessions'])
