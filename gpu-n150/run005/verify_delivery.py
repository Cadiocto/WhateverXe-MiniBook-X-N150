"""Offline replay of a RUN005 handoff. No device, network or CI access."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys
from replay import manifest, validate
from relocations import audit
from compare import same

ROOT = Path(__file__).resolve().parents[2]
GPU = ROOT/'gpu-n150'
PY = [sys.executable,'-B']


def check():
    sp.run(['sha256sum','-c','--strict','--quiet','SHA256SUMS.txt'],cwd=ROOT,check=True)
    data = json.loads((ROOT/'GIT-MANIFEST.json').read_text())
    for name,row in data['files'].items():
        raw = (ROOT/name).read_bytes()
        same(hashlib.sha256(raw).hexdigest()==row['sha256'] and len(raw)==row['bytes'] and
             hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['blob'],name)
    print('Git records',len(data['files']),data['head'],flush=True)
    inputs = {}
    for run in data['actions']:
        for a in run['artifacts']:
            directory = ROOT/'evidence'/(run['stage']+'-'+str(a['id']))
            record = manifest(directory)
            same(record.get('SHA',record.get('sha'))==run['sha'] and
                 str(record.get('RUN_ID',record.get('run')))==str(run['id']) and
                 int(record.get('RUN_ATTEMPT',record.get('attempt')))==run['attempt'],'CI ref')
            kind = 'evidence' if 'REF' in record else 'outputs'
            inputs[run['stage'],kind] = directory
    for run in data['actions']:
        stage = run['stage']
        if not stage.startswith('R5-'):
            continue
        ev = inputs[stage,'evidence']
        if run['conclusion']!='success':
            same(json.loads((ev/'status.json').read_text())['execution']=='FAIL','previous failure')
            continue
        summary = validate(ev,inputs[stage,'outputs'],inputs['R4-R03','evidence'],
                           run['sha'],run['id'],run['attempt'])
        # Convert tuples to their serialized JSON form before comparison.
        same(json.loads(json.dumps(summary))==json.loads(
            (GPU/'evidence/run005'/(stage+'.json')).read_text()),'replay report')
        same(audit(ev)==json.loads((GPU/'evidence/run005'/(stage+'-relocations.json')).read_text()),
             'relocation target')
        print(stage,'verified',flush=True)
    a0 = inputs['A0-R06','evidence']
    a1 = inputs['A1-R02','evidence']
    n4 = inputs['N4-R01','evidence']
    vm = inputs['R4-R03','evidence']
    t = GPU/'run004'
    e = GPU/'evidence/run004'
    for name,args in [('abi.py',['baseline',a1]),('spec_types.py',[vm,n4]),
                      ('release_delta.py',[vm,a1,n4])]:
        target = {'abi.py':'baseline','spec_types.py':'spec-types','release_delta.py':'release-delta'}[name]
        same(sp.check_output(PY+[t/name,*args])==(e/(target+'.json')).read_bytes(),target)
    for name,args in [('N4-R01',[n4]),('R4-R03',[vm,a0])]:
        rev = next(r['sha'] for r in data['actions'] if r['stage']==name)
        same(sp.check_output(PY+[t/'verify_run.py',args[0],rev,*args[1:]])==
             (e/(name+'.json')).read_bytes(),name)
    for directory in (t,GPU/'run005'):
        sp.run(PY+['-m','unittest','discover','-q'],cwd=directory,check=True)
    sp.run(PY+[GPU/'ci/test_ci.py','-q'],check=True,stdout=sp.DEVNULL)
    sp.run(['bash','local.sh'],cwd=t,check=True)
    for path in (t/'drain_model.py',GPU/'run005/publication.py'):
        sp.run(PY+[path],check=True)
    sp.run(PY+[GPU/'run005/isolate.py',ROOT/'fixtures/port'],check=True)
    p = sp.run(PY+[GPU/'run005/before.py',ROOT/'fixtures/run004'],capture_output=True)
    same(p.returncode==1 and p.stdout==(GPU/'evidence/run005/before.log').read_bytes(),
         'expected TL-GPU-001 witness')
    p = sp.run(PY+['-m','unittest',
                  'test_resources.Resources.test_map_reservation_is_exclusive_until_retired'],
               cwd=ROOT/'fixtures/pre-reservation/gpu-n150/run005',capture_output=True)
    same(p.returncode==1 and b'AssertionError: Refused not raised' in p.stderr,
         'expected overlapping reservation witness')
    print('All checks completed. Two expected model failures reproduced. No hardware tested.')


if __name__ == '__main__':
    check()
