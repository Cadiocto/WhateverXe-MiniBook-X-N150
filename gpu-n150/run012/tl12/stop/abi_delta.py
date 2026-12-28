#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare Linux partial links only. Original ZIPs stay in separate run directories."""
from pathlib import Path
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tl11/package'))
import review as rv
from review import require


def read(directory,run,commit):
    item, = rv.obj((directory/'artifacts.json').read_bytes())['artifacts']
    path=directory/(str(item['id'])+'.zip')
    require(item['name']==f'TL11-Linux-{run}-1' and item['workflow_run']['id']==run
            and item['workflow_run']['head_sha']==commit and
            'sha256:'+rv.file_digest(path)==item['digest'], 'artifact')
    print(run,commit,item['id'],item['digest'])
    with zipfile.ZipFile(path) as archive:
        require(rv.read(archive,'input').decode().splitlines()[0]==commit,'input')
        files={p for p in rv.inventory(archive) if p.endswith('.nm')}
        require(len(files)==28,'expected 7 groups for each input')
        return {p:{row.split()[-1] for row in rv.read(archive,p).decode().splitlines()
                   if row.split()[:1]==['U']} for p in files}


if __name__=='__main__':
    old=read(Path(sys.argv[1]),52248993299,'ff032266a5c4db0c817e1331ae5bc8996f706c0b')
    new=read(Path(sys.argv[2]),52298343176,'fe4133dfc7bce9c1cbf1257ed0759548d0b42385')
    require(old.keys()==new.keys(),'different .nm groups')
    changed={k for k in old if old[k]!=new[k]}
    require(changed=={'paired-'+a+'/headless.nm' for a in ('A0','A1')},'changed group')
    for k in sorted(changed):
        require(new[k]==old[k]|{'lkpi_npe_snapshot_v1'},'unexpected delta')
        print(k,'only new import lkpi_npe_snapshot_v1')
    print('26 other groups unchanged. CPU object lists only.')
