"""Recompute the original gates and compare RUN006 with the pinned RUN005 result."""
import json
from pathlib import Path
import sys
from sdk import PROBES, HEADERS
from platform_evidence import versions

HERE = Path(__file__).resolve().parent
GPU = HERE.parent
sys.path.insert(0,str(GPU/'run005'))
from replay import load, same, validate, manifest
from relocations import audit

LABEL = 'properties invalid=36064 denied=146464 events=0 control_equal=1464 raw_null=1464'
TRACE = ('lifetime traces=606 steps=20797 accepted=7158 denied=13639 undo_orders=9 '
         'sha256=3731ce31f7d9784946d0629a2d9997ed81468465a88584e957d34070cc275198')
DDI = 'DDI type checks=9 cookie checks=3 wrong_type=refused runtime=NOT_TESTED'
STACK = 'Stack inventory 16 runtime=NOT_TESTED'


def markers(text,guest):
    lines = text.splitlines()
    for tag in ('headless '+LABEL,'display '+LABEL,TRACE,*([DDI,STACK] if guest else [])):
        same(lines.count(tag)==1,tag)
    if not guest:
        same(DDI not in lines and STACK not in lines,'mixed platforms')


def inventory(data):
    same(set(data)==set(PROBES),'component names')
    groups = {}
    for key,item in sorted(data.items()):
        status = item['status']
        same(status in {'NO_PC_MATCH','LINKED','METADATA_ONLY','FLAGS_FAILED','LINK_FAILED'},key)
        same(bool(item['version'])==(status!='NO_PC_MATCH'),key+' version')
        if status=='LINKED':
            same(PROBES[key] and item['flags'] and item['needed'],key+' link')
        if status=='METADATA_ONLY':
            same(PROBES[key] is None,key+' metadata')
        if status=='LINK_FAILED':
            same(bool(item['diagnostic']),key+' diagnostics')
        groups.setdefault(status,[]).append(key)
    return groups


def analyze(evidence, outputs, r4, r5, sha, run, attempt):
    before = manifest(r5)
    same(before['SHA']=='6c341cd5f433f25efffeefdf2de3dee0220c4b32'
         and str(before['RUN_ID'])=='50278544129','wrong control')
    raw = validate(evidence,outputs,r4,sha,run,attempt)
    record = json.loads(json.dumps(raw))
    steps = record['control']['status']['steps']
    stage = record['control']['status']['stage']
    expected = 42 if stage.startswith('R7-R') else (39 if stage=='R6-R01' else 40)
    same(stage.startswith(('R6-R','R7-R')) and len(steps)==expected,'native steps')
    base = load(GPU/'evidence/run005/R5-R02.json')
    for key in ('modules','sdk','kernel','ctf_members','ctf_same_as_A1','hosted'):
        same(record['control'][key]==base['control'][key],'R5 control '+key)
    same(record['candidate']==base['candidate'],'R5 isolated links')
    same(audit(evidence)==load(GPU/'evidence/run005/R5-R02-relocations.json'),'R5 internal targets')
    for name in ('inspection.json','isolated/inspection.json','isolated/links.json'):
        same(load(evidence/name)==load(r5/name),name)
    for name in ('guest','hosted'):
        markers((evidence/(name+'.log')).read_text(errors='replace'),name=='guest')
    sdk = {path:digest for digest,path in
           (s.split('  ',1) for s in (evidence/'sdk.sha256').read_text().splitlines())}
    same(all(sdk['sys/'+k]==v for k,v in HEADERS.items()),'headers')
    packages = versions((evidence/'packages-before.txt').read_text())
    same(packages==load(GPU/'evidence/run006/platform.json')['vm'],'VM IPS')
    record['run006'] = dict(ddi=DDI,vm_packages=packages,headers=HEADERS,properties=LABEL,
                            lifetime=TRACE,stack=inventory(load(evidence/'stack.json')),
                            isolated_identical_to='R5-R02',hardware='NOT TESTED')
    if stage!='R6-R01':
        from clients import validate as validate_clients
        clients = load(evidence/'clients.json')
        validate_clients(clients,load(evidence/'stack.json'))
        same(record['run006']['stack']==load(GPU/'evidence/run006/R6-R01.json')['run006']['stack'],
             'R6-R01 stock probe results changed')
        record['run006']['clients'] = clients
    return record


if __name__=='__main__':
    if len(sys.argv)!=8:
        sys.exit('review.py EVIDENCE OUTPUTS R4_EVIDENCE R5_EVIDENCE SHA RUN ATTEMPT')
    print(json.dumps(analyze(*map(Path,sys.argv[1:5]),*sys.argv[5:]),indent=2,sort_keys=True))
