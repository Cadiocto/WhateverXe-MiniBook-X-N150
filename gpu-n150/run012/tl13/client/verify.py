# SPDX-License-Identifier: MIT
"""Offline verification of the isolated OpenIndiana client build."""
from pathlib import Path
import io
import json
import tarfile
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

INPUTS = {
    52543449441: (18155735699, 'd9f56efff4fcd433ea4bc443114b2b6ddb34b535',
                  '169140e9445ad421464fbb37374eb8748c36200f0e3554599a4d0eefd8623b08'),
    52467540307: (18122446888, '10808f82cf2e631eba24fb83686ed0d0ec7bdba4',
                  'efd4b44ef04f886bdb620503dace0ff292fc2017591011445a46d84638e28b9f'),
    52464107905: (18121635228, '1f01452befd633f55f670fcfdc1d31fbb17bd2ae',
                  'e56cb09d3bbd39f472a8cfd98eff7c494e727baa233f67b5a9b70fa04322147b'),
}


def verify(directory):
    meta, = rv.obj((directory/'artifacts.json').read_bytes())['artifacts']
    wf = meta['workflow_run']
    run = wf['id']
    require(run in INPUTS, 'unknown run')
    ident, head, digest = INPUTS[run]
    path = directory/(str(ident)+'.zip')
    require(wf['head_sha']==head and wf['head_branch']==rv.BRANCH and
            wf['repository_id']==wf['head_repository_id']==rv.REPO_ID and
            meta['name']==f'TL13-client-{run}-1' and
            meta['id']==ident and meta['expired'] is False and meta['digest']=='sha256:'+digest and
            path.stat().st_size==meta['size_in_bytes'] and rv.file_digest(path)==digest,'identity')
    req='gpu-n150/run012/tl13/client/request.txt'
    parent=rv.git(ROOT,'rev-parse',head+'^').decode().strip()
    require(rv.git(ROOT,'diff','--name-only',parent,head).decode().splitlines()==[req] and
            rv.git(ROOT,'show',head+':'+req)==(parent+'\n').encode(),'isolated request')
    src=HERE.parents[1]/'tl12/client'
    with tempfile.TemporaryDirectory() as tmp:
        # Build the *recorded* tree, independently of later edits to the client.
        root = 'gpu-n150/run012'
        parts = ['tl10/first','tl11/first','tl11/recovery/preflight',
                 'tl12/stop','tl12/client']
        tree = rv.git(ROOT,'archive',head,*(root+'/'+x for x in parts))
        with tarfile.open(fileobj=io.BytesIO(tree)) as archive:
            require(all(m.isfile() or m.isdir() for m in archive),'source file type')
            archive.extractall(tmp,filter='data')
        stage = Path(tmp)/root/'tl12/client'
        require((stage/'review.py').read_bytes()==(src/'review.py').read_bytes(),
                'changed verifier')
        sp.run(['bash',stage/'stage.sh',Path(tmp)/'client'],check=True,stdout=sp.DEVNULL)
        manifest=(Path(tmp)/'client.sha256').read_bytes()
    with zipfile.ZipFile(path) as z:
        rv.inventory(z)
        require(not z.testzip(), 'bad member')
        read=lambda n:rv.read(z,n)
        require(read('input')==rv.git(ROOT,'rev-parse',head,head+'^',head+'^{tree}'),'source')
        require(read('client-src.sha256')==read('client/inputs.sha256')==manifest,'client inputs')
        vm=rv.obj(read('qemu-vm-acceleration.json'))
        require(vm['status']=='PASS' and vm['tcg']=='NOT USED' and vm['accelerator']=='KVM ONLY'
                and vm['actual_vm_qemu_launches']==1 and read('vm-image.sha256').split()[0]==
                b'9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82','guest')
        report=runpy.run_path(str(src/'review.py'))['verify'](lambda n:read('client/'+n))
        if run != 52464107905:
            require(read('client/synthetic.txt').splitlines()[1:] == [
                b'BEGIN rejected mismatched device, unpublished ticket, single END',
                b'fork child denied, parent ended once'], 'Iris grant and fork')
            report['device_and_fork'] = 2
        if run == 52543449441:
            require(read('client/synthetic.txt').splitlines()[0] ==
                    b'16 synthetic cases. Private export, 1120 bytes, 3072 words, failures, duplicate and busy. '
                    b'2 inconsistent cleanup replies rejected. No GPU.', 'missing cleanup evidence')
            require(len(z.infolist()) == 27 and rv.sha(manifest) ==
                    '9fb0cddf35454b04f07ebb6341ae7b7df07ae3f4bef305e41943af47366cc919',
                    'client 3 inventory')
            report.update(parent=parent, tree=rv.git(ROOT,'rev-parse',head+'^{tree}').decode().strip(),
                          inconsistent_cleanup_rejected=2)
        return dict(report,commit=head,run=wf['id'],artifact=meta['id'],archive=digest,
                    input_sha256=rv.sha(manifest),platform=read('client/platform.txt').decode().splitlines())


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),indent=2,sort_keys=True))
