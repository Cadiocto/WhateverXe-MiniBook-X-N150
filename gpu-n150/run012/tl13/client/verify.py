# SPDX-License-Identifier: MIT
"""Offline verification of the isolated OpenIndiana client build."""
from pathlib import Path
import json
import runpy
import subprocess as sp
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(HERE.parents[1]/'tl11/package'))
import review as rv
from review import require

HEAD = '1f01452befd633f55f670fcfdc1d31fbb17bd2ae'
DIGEST = 'e56cb09d3bbd39f472a8cfd98eff7c494e727baa233f67b5a9b70fa04322147b'


def verify(directory):
    meta, = rv.obj((directory/'artifacts.json').read_bytes())['artifacts']
    wf = meta['workflow_run']
    path = directory/'18121635228.zip'
    require(wf['head_sha']==HEAD and wf['head_branch']==rv.BRANCH and
            wf['repository_id']==wf['head_repository_id']==rv.REPO_ID and
            wf['id']==52464107905 and meta['name']=='TL13-client-52464107905-1' and
            meta['id']==18121635228 and meta['digest']=='sha256:'+DIGEST and
            path.stat().st_size==meta['size_in_bytes'] and rv.file_digest(path)==DIGEST,'identity')
    req='gpu-n150/run012/tl13/client/request.txt'
    parent=rv.git(ROOT,'rev-parse',HEAD+'^').decode().strip()
    require(rv.git(ROOT,'diff','--name-only',parent,HEAD).decode().splitlines()==[req] and
            rv.git(ROOT,'show',HEAD+':'+req)==(parent+'\n').encode(),'isolated request')
    src=HERE.parents[1]/'tl12/client'
    with tempfile.TemporaryDirectory() as tmp:
        sp.run(['bash',src/'stage.sh',Path(tmp)/'client'],check=True,stdout=sp.DEVNULL)
        manifest=(Path(tmp)/'client.sha256').read_bytes()
    with zipfile.ZipFile(path) as z:
        rv.inventory(z)
        require(not z.testzip(), 'bad member')
        read=lambda n:rv.read(z,n)
        require(read('input')==rv.git(ROOT,'rev-parse',HEAD,HEAD+'^',HEAD+'^{tree}'),'source')
        require(read('client-src.sha256')==read('client/inputs.sha256')==manifest,'client inputs')
        vm=rv.obj(read('qemu-vm-acceleration.json'))
        require(vm['status']=='PASS' and vm['tcg']=='NOT USED' and vm['accelerator']=='KVM ONLY'
                and vm['actual_vm_qemu_launches']==1 and read('vm-image.sha256').split()[0]==
                b'9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82','guest')
        report=runpy.run_path(str(src/'review.py'))['verify'](lambda n:read('client/'+n))
        return dict(report,commit=HEAD,run=wf['id'],artifact=meta['id'],archive=DIGEST,
                    input_sha256=rv.sha(manifest),platform=read('client/platform.txt').decode().splitlines())


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),indent=2,sort_keys=True))
