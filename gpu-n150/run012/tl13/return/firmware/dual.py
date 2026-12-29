# SPDX-License-Identifier: MIT
"""Two isolated FAT markers. No guest OS, physical device, host ESP or network."""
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

# An empty secondary slot is modelled by a disk with no EFI executable.
# The port is not removed, so both SATA routes must remain unchanged.
SEQUENCE = (
    ('empty','stock'), ('trial','early'), ('empty','stock'),
    ('trial','trial'), ('trial','trial'), ('empty','stock'), ('empty','stock'),
)


def check(doc):
    require(type(doc) is list and len(doc)==len(SEQUENCE), 'boot count')
    seen = {}
    def same(k,v):
        require(seen.setdefault(k,v)==v,'changed '+k)
    for i, (row,(medium,observed)) in enumerate(zip(doc,SEQUENCE)):
        require(set(row)=={'id','medium','expected','current','stock','slot','route',
                           'before','after','marker'}, 'fields')
        require(row['id']==i and type(row['id']) is int and row['medium']==medium
                and row['expected']==observed, 'sequence')
        for k in ('stock','slot','route','before','after'):
            require(isinstance(row[k],str) and re.fullmatch('[a-f0-9]{64}',row[k]), k)
        same('fixed',row['stock'])
        same('image-'+medium,row['slot'])
        same('route',row['route'])
        if i:
            require(row['before']==doc[i-1]['after'],'broken EFI continuity')
        else:
            require(row['before']!=row['after'],'missing initial boot')
        n = row['current']
        if observed=='early':
            require(n is None and row['marker'] is None, 'late interruption')
        else:
            require(type(n) is int and 0<=n<=65535, 'BootCurrent')
            require(row['marker']==f'TL13-{observed.upper()}-{n:04X}-END', 'EFI marker')
            same('current-'+observed,n)
    require(len({seen[k] for k in ('fixed','image-empty','image-trial')})==3,
            'shared image identity')
    require(seen['current-stock']!=seen['current-trial'],'ambiguous EFI route')
    return {'boots':len(doc),'stock':seen['current-stock'],'trial':seen['current-trial'],
            'trial_repeated':True,'power_cycle_alone':False,'physical_return':'UNKNOWN'}


def run(prefix, root):
    share = prefix/'share'
    fw = root/'persistent.fd'
    shutil.copyfile(share/'OVMF'/'OVMF_VARS_4M.fd',fw)
    images = {k:lab.build(prefix,root,k) for k in ('stock','trial','empty')}
    hashes = {k:sha(f) for k,f in images.items()}
    rows = []
    for i,(medium,observed) in enumerate(SEQUENCE):
        before = sha(fw)
        got = lab.boot(share,root,images[medium],fw,observed,stock=images['stock'])
        require({k:sha(f) for k,f in images.items()}==hashes,'disk changed')
        markers = re.findall(rb'TL13-(?:STOCK|TRIAL)-[A-Fa-f0-9]{4}-END',
                             (root/'serial.txt').read_bytes())
        require(len(markers)==int(got is not None),'marker count')
        record = dict(id=i,medium=medium,expected=observed,current=got,before=before,
                      after=sha(fw),route=boot_route(fw.read_bytes()),
                      stock=hashes['stock'],slot=hashes[medium],
                      marker=markers[0].decode().upper() if markers else None)
        print(json.dumps(record,sort_keys=True),flush=True)
        rows.append(record)
    print(json.dumps(check(rows),sort_keys=True),flush=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        run(Path('/usr'),Path(work))
