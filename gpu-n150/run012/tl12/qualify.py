# SPDX-License-Identifier: MIT
"""Additional TL12 checks on one verified pair. No artifact is executed."""
from pathlib import Path
import argparse
import importlib.util
import subprocess as sp
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'tl11/package'))
import calls
import review as rv
from review import require

spec = importlib.util.spec_from_file_location('client_review', HERE/'client/review.py')
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)
SNAP = 'lkpi_npe_snapshot_v1'
OWNER = 'vgatext_npe_check3'
TRANSFER = 'vgatext_npe_transfer'
SERVICE = {'lkpi_npe_'+s for s in (
    'probe_check3','receipt_v1','submit','shutdown','data_alloc','data_discard')}


def snapshot(data, expected):
    info = calls.analyze(data, external=(SNAP,), internal=())
    rows = info['calls']
    require(len(rows) == int(expected) and all(c['caller'].split('.')[0] in
            {'i915_driver_remove','i915n_snapshot_stop'} for c in rows),
            'snapshot location')
    return info


def service(data, paired, *, watched=False, worker=False):
    info = calls.analyze(data, external=SERVICE, internal=(TRANSFER,))
    rows = info['calls']
    require({c['target'] for c in rows} == (SERVICE|{TRANSFER} if paired else set()),
            'console call set')
    receipt = 'lkpi_npe_receipt_v1'
    controls = {'vgt_expire', 'vgt_live'} if watched and paired else set()
    if worker and paired:
        controls.update(('vgt_collect', 'vgt_disconnect'))
        task = calls.analyze(data, external=('ddi_taskq_dispatch',), internal=(OWNER,))['calls']
        require(sorted((c['caller'].split('.')[0], c['target']) for c in task) ==
                [('vgatext_npe_service', 'ddi_taskq_dispatch'), ('vgt_worker', OWNER)],
                'private service to DDI and worker to CHECK-3')
        info['taskq'] = task
    for c in rows:
        caller = c['caller'].split('.')[0]
        require(caller == OWNER or (caller in controls and c['target'] == receipt),
                'console caller')
    readers = [c['caller'].split('.')[0] for c in rows if c['target'] == receipt]
    require(readers.count(OWNER) >= 2*int(paired), 'OPEN and FINISH call sites')
    require(all(readers.count(c) == 1 for c in controls), 'watchdog call sites')
    return info


def check(archives, review, digest):
    meta = rv.verify(review, digest)
    src = meta['source']
    repo = HERE.parents[2]
    actual, _ = rv.source(repo, src['commit'], src['review_commit'])
    require(src == actual and SNAP in src['lkpi_exports'], 'TL12 source')
    # Source identity is verified above. Preserve the accepted TL12 build
    # without allowing the new candidate to omit the watchdog call sites.
    watched = src['commit'] != 'f7736daf4cb38e95ff26b3ae130e4a4591bbbb12'
    index = rv.obj((archives/'artifacts.json').read_bytes())
    records = rv.lookup(index, archives, src, meta['run'], meta['attempt'])
    require(records == meta['artifacts'], 'archive identities')
    # Rebuild the manifest from the reviewed local sources. Never run guest
    # scripts or load guest binaries from an evidence archive.
    with tempfile.TemporaryDirectory() as d:
        sp.run(['bash', HERE/'client/stage.sh', Path(d)/'src'], check=True,
               stdout=sp.DEVNULL)
        manifest = (Path(d)/'src.sha256').read_bytes()
    result = {}
    for profile in rv.PROFILES:
        def path(role):
            return archives/(str(records[profile+'/'+role]['id'])+'.zip')
        paired = profile == 'paired'
        with zipfile.ZipFile(path('evidence')) as evidence, zipfile.ZipFile(path('native')) as native:
            rv.verify_pair(evidence, native)
            read = lambda k: rv.read(evidence, 'client/'+k)
            require(read('inputs.sha256') == manifest, 'client files differ')
            require(rv.read(evidence, 'steps-a01.tsv').splitlines().count(
                b'check3-client\t0') == 1, 'guest client step')
            row = {'client':client.verify(read),
                   'console':service(rv.read(native,'shared/sdk/providers/vgatext'),paired,watched=watched,worker=src.get('service_v1',False))}
            for label in rv.LABELS:
                for kind in ('headless','display'):
                    prefix = f'{label}/i915n/{kind}64/'
                    row[label+'/'+kind] = [snapshot(rv.read(native,prefix+n),
                          paired and kind=='headless') for n in ('obj/i915_driver.o','i915n')]
            result[profile] = row
    return dict(run=meta['run'], attempt=meta['attempt'], commit=src['commit'],
                client_inputs_sha256=rv.sha(manifest), review_sha256=digest, profiles=result,
                scope='Static amd64 calls and guest client controls. Hardware HOLD.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    parser.add_argument('review', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    print(rv.encode(check(args.archives,args.review,args.sha256)).decode(), end='')
