"""Standalone offline replay, including accepted R5 checks and negative fixtures."""
from pathlib import Path
import json
import subprocess as sp
import sys
from review import analyze, load, same, HERE, GPU, TRACE, LABEL

ROOT = GPU.parent
PY = [sys.executable,'-B']


def check():
    entries = (ROOT/'SHA256SUMS.txt').read_text().splitlines()
    names = {line.split('  ',1)[1] for line in entries}
    existing = {str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file()}
    same(len(entries)==len(names) and names==existing-{'SHA256SUMS.txt'},'outer inventory')
    sp.run(PY+[GPU/'run005/verify_delivery.py'],cwd=ROOT,check=True)
    data = load(ROOT/'GIT-MANIFEST.json')
    expected = ('cb5a86a83c6feb8666a590aacd9c8377bd9d3fa3'
                if any(r['stage'].startswith('R9-') for r in data['actions']) else
                '8208f5ae6d32880d62621fdd1ae0338934e6c03c'
                if any(r['stage'].startswith('R8-') for r in data['actions']) else
                'cb7bcc6642fae066e1d86c6b0ec5fc434b0ecfa6'
                if any(r['stage'].startswith('R7-') for r in data['actions']) else
                'bc1c3fec611b16ddc85112aaf8fa864c5ae9788d')
    same(data['base']==expected,'baseline')
    inputs = {}
    count = 0
    for run in data['actions']:
        stage = run['stage']
        for art in run['artifacts']:
            path = ROOT/'evidence'/(stage+'-'+str(art['id']))
            record = load(path/'manifest.json')
            kind = 'evidence' if 'REF' in record else 'outputs'
            same((stage,kind) not in inputs,'duplicate')
            inputs[stage,kind] = path
            n = len((path/'SHA256SUMS.txt').read_text().splitlines())
            same(n==art['n'],stage+' inner record count')
            count += n
    fresh = load(GPU/'evidence/run006/actions.json')['runs']
    same(fresh and fresh==[r for r in data['actions'] if r['stage'].startswith('R6-')],'run set')
    for run in fresh:
        stage = run['stage']
        ev = inputs[stage,'evidence']
        status = load(ev/'status.json')
        same(status==run['qualification'] and status['stage']==stage,'status')
        if run['conclusion']!='success':
            same(status['execution']=='FAIL','previous failure')
            continue
        result = analyze(ev,inputs[stage,'outputs'],inputs['R4-R03','evidence'],
                         inputs['R5-R02','evidence'],run['sha'],run['id'],run['attempt'])
        same(result==load(GPU/'evidence/run006'/(stage+'.json')),'R6 result')
        print(stage,'verified',flush=True)
    sp.run(PY+['-m','unittest','discover','-s',HERE,'-q'],check=True)
    b = sp.check_output(PY+[HERE/'qualify.py',ROOT/'fixtures/port'],text=True)
    c = sp.check_output(PY+[HERE/'lifetime.py'],text=True)
    same(all(x+' '+LABEL in b.splitlines() for x in ('headless','display')) and
         c.splitlines()==[TRACE],'replayed B and C')
    print(b,c,sep='')
    print('Checksums',len(entries),'inner',count,'artifacts',len(inputs))
    print('RUN006 offline replay complete. No GPU runtime claims.')


if __name__=='__main__':
    check()
