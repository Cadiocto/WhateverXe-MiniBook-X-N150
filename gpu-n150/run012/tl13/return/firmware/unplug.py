# SPDX-License-Identifier: MIT
"""Observe real removal of a disposable SATA disk from a powered-down VM."""
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import rehearse as lab
from persistent import boot_route, require
from return_vm import sha

# Keep the secondary disk present on SATA 1 for the entire experiment.
# No placeholder media on SATA 0 for the two final cold boots.
SEQUENCE = (
    ('empty','stock'), ('trial','early'), ('empty','stock'),
    ('trial','trial'), ('trial','trial'), ('absent','stock'), ('absent','stock'),
)


def check(rows):
    require(type(rows) is list and len(rows)==len(SEQUENCE), 'boot count')
    seen={}
    def same(key,value):
        require(seen.setdefault(key,value)==value, 'changed '+key)
    def digest(value):
        return type(value) is str and re.fullmatch('[a-f0-9]{64}',value)
    fields={'id','medium','expected','before','after','route','current','path','marker',
            'blocks','drives'}
    for i,(row,(medium,observed)) in enumerate(zip(rows,SEQUENCE)):
        require(type(row) is dict and set(row)==fields, 'report fields')
        require(type(row['id']) is int and row['id']==i and row['medium']==medium
                and row['expected']==observed, 'sequence')
        require(all(digest(row[k]) for k in ('before','after','route')), 'EFI hashes')
        if i:
            require(row['before']==rows[i-1]['after'] and row['before']!=rows[0]['before'],
                    'EFI continuity')
        require(row['after']!=rows[0]['before'], 'reset EFI template')
        absent=medium=='absent'
        same('detached' if absent else 'dual', row['route'])
        require(type(row['blocks']) is int and row['blocks']==(3 if absent else 4),
                'QMP device count')
        drives=row['drives']
        require(type(drives) is dict and set(drives)==({'fixed'} if absent else {'fixed','disk0'})
                and all(digest(x) for x in drives.values()), 'QMP disks')
        same('stock-disk', drives['fixed'])
        if not absent:
            same(medium+'-disk', drives['disk0'])
        n=row['current']
        if observed=='early':
            require(n is None and row['path'] is None and row['marker'] is None,
                    'late interruption')
            continue
        require(type(n) is int and 0<=n<=65535 and
                row['marker']==f'TL13-{observed.upper()}-{n:04X}-END', 'BootCurrent')
        same(observed+'-number',n)
        port=1 if observed=='stock' else 0
        path=row['path']
        require(type(path) is str and re.fullmatch(
                r'PciRoot\(0x0\)/Pci\(0x[0-9A-Fa-f]+,0x0\)/Sata\(0x'+str(port)+
                r',0xFFFF,0x0\)',path), 'firmware SATA path')
        same('controller',path.split('/Sata')[0])
    require(len({seen[k+'-disk'] for k in ('stock','empty','trial')})==3,
            'image identity')
    require(seen['stock-number']!=seen['trial-number'], 'ambiguous EFI selections')
    return dict(boots=len(rows),stock=seen['stock-number'],trial=seen['trial-number'],
                cold_stock_after_removal=2,route_changed=seen['dual']!=seen['detached'],
                power_cycle_alone=False,physical_return='UNKNOWN',os_tested=False)


def run(prefix, root):
    share = prefix/'share'
    fw = root/'persistent.fd'
    shutil.copyfile(share/'OVMF'/'OVMF_VARS_4M.fd',fw)
    images = {k:lab.build(prefix,root,k) for k in ('stock','trial','empty')}
    hashes = {k:sha(f) for k,f in images.items()}
    rows = []
    for i,(medium,observed) in enumerate(SEQUENCE):
        before = sha(fw)
        qmp = {}
        got = lab.boot(share,root,images.get(medium),fw,observed,
                       stock=images['stock'],observation=qmp)
        require({k:sha(f) for k,f in images.items()}==hashes,'disk changed')
        data = (root/'serial.txt').read_bytes()
        markers = re.findall(rb'TL13-(?:STOCK|TRIAL)-[A-Fa-f0-9]{4}-END',data)
        require(len(markers)==int(got is not None)==data.count(b'TL13-'),'marker count')
        paths = re.findall(rb'BdsDxe: starting Boot([A-Fa-f0-9]{4}) [^\r\n]*? from ([^\r\n]+)',data)
        require(len(paths)==len(markers),'boot selection count')
        if paths:
            require(int(paths[0][0],16)==got,'BootCurrent vs selected boot option')
        record = dict(id=i,medium=medium,expected=observed,current=got,before=before,
                      after=sha(fw),route=boot_route(fw.read_bytes()),
                      path=paths[0][1].decode() if paths else None,
                      marker=markers[0].decode().upper() if markers else None,**qmp)
        print(json.dumps(record,sort_keys=True),flush=True)
        rows.append(record)
    print(json.dumps(check(rows),sort_keys=True),flush=True)
    return rows


if __name__=='__main__':
    prefix = Path(sys.argv[1] if len(sys.argv)>1 else '/usr').resolve(strict=True)
    with tempfile.TemporaryDirectory() as work:
        run(prefix,Path(work))
