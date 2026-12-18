"""Recompute the qualification from extracted Actions metadata. No kernel execution."""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess as sp
import sys
from compare import compare, same

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run004'))
from verify_run import verify


def load(path):
    return json.loads(path.read_text())


def manifest(folder):
    sp.run([sys.executable,'-B',HERE.parent/'ci/verify.py','SHA256SUMS.txt'],
           cwd=folder,check=True,stdout=sp.DEVNULL)
    names = {s.split('  ',1)[1] for s in (folder/'SHA256SUMS.txt').read_text().splitlines()}
    same(names == {str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file()}
         - {'SHA256SUMS.txt'},'unexpected inventory entries')
    return load(folder/'manifest.json')


def validate(root, output, previous, revision, run, attempt):
    m = manifest(root)
    o = manifest(output)
    old = manifest(previous)
    same(old['SHA']=='3e111898bf91b11a50b4f0f804d8e0cd862edf68' and
         str(old['RUN_ID'])=='50250384606','R4 reference')
    same(m['SHA']==o['sha']==revision and str(m['RUN_ID'])==str(o['run'])==str(run)
         and str(m['RUN_ATTEMPT'])==str(o['attempt'])==str(attempt),'identity')
    same(m['REPOSITORY']=='Cadiocto/WhateverXe-MiniBook-X-N150' and
         m['request']['stage']==o['stage'] and re.fullmatch(r'R[567]-R\d{2,3}',o['stage'])
         and m['pins']==load(HERE.parent/'ci/pins.json'),'request')
    result = verify(root,revision)
    steps = result['status']['steps']
    extra = {'isolated-link','recheck-tree','trace-sanitizers','resource-models','attach-traces'}
    if o['stage'].startswith(('R6-R','R7-R')):
        extra.update(('typed-snapshots','bo-lifetime','typed-sanitizers',
                      'lifetime-sanitizers','type-contract','stack-inventory'))
        if o['stage']!='R6-R01':
            extra.add('staged-clients')
    if o['stage'].startswith('R7-R'):
        extra.update(('batch-lifetime','components'))
    same(set(steps)==set(load(previous/'status.json')['steps'])|extra and
         set(steps.values())=={'0'},'step set')
    rows = (root/'steps.tsv').read_text().splitlines()+(root/'hosted.tsv').read_text().splitlines()
    same(len(rows)==len(steps) and dict(x.split('\t') for x in rows)==steps,'step ledger')
    for log in ('guest.log','hosted.log'):
        text = (root/log).read_text(errors='replace')
        for tag in ('display','headless'):
            same(re.search(r'^'+tag+r' checks=\d+ denied=71404 events_on_denial=0 legacy_trace_equal=732$',
                           text,re.M),log+' '+tag)
        if log=='guest.log':
            same('Ran 16 tests' in text and 'Ran 25 tests' in text and
                 'test_restore_after_partial_link' in text and 'test_submit_races_with_retirement' in text and
                 'test_map_reservation_is_exclusive_until_retired' in text,'new tests')
    lines = (root/'source-before.txt').read_text().splitlines()
    same(len(lines)==1579 and (root/'source-after-isolated.txt').read_text().splitlines()[-len(lines):]
         ==lines,'post-link source')
    for name,item in load(root/'inspection.json').items():
        same(load(output/(name+'.json'))==item,name+' output')
    same({p.name for p in output.glob('*.json')} ==
         {'manifest.json'}|{name+'.json' for name in result['modules']},'output names')
    comparison = json.loads(sp.check_output([sys.executable,'-B',HERE.parent/'tools/compare_runs.py',
                                            '--require-identical-modules',previous,root]))
    for key in ('original','objects','proto','sdk','mapfiles'):
        inv = comparison[key]
        same(inv['unchanged']==inv['counts'][0]==inv['counts'][1],key)
    for k,item in comparison['ELF'].items():
        same(all(item[x] for x in ('same_elf_bytes','same_relocation_multiset','same_chosen_providers',
                                   'same_nm','same_imports')),k+' control')
    candidate = compare(root)
    shadow = root/'isolated'
    same(candidate==load(shadow/'comparison.json'),'candidate replay')
    inventory = {key:value for value,key in (l.split('  ',1) for l in
                                             (root/'objects.sha256').read_text().splitlines())}
    for name,row in candidate.items():
        prefix = 'usr/src/uts/intel/i915n/'+name+'64/obj/'
        expected = sorted(k for k in inventory if k.startswith(prefix))
        same(row['links']['original_tu']==inventory[prefix+'illumos/i915_illumos.o'] and
             len(expected)==row['links']['objects'],name+' original TU')
        a,b = [load(shadow/name/(v+'.json')) for v in ('control','candidate')]
        same(a['cc'][:a['cc'].index('-MF')]==b['cc'][:b['cc'].index('-MF')],name+' cc flags')
        at = a['ld'].index('-o')
        same(a['ld'][:at+2]==b['ld'][:at+2],name+' ld flags and output')
        same(row['links']['alternate'] != row['links']['control'] and
             row['links']['names'][0] == a['ld'][at+1] and
             row['links']['names'][1] != row['links']['names'][0],name+' path control')
        for record in (a,b):
            objects = record['ld'][at+2:]
            same(len(objects)==len(expected),name+' count')
            for path,key in zip(objects,expected):
                if key==prefix+'illumos/i915_illumos.o':
                    same(path==record['cc'][-1],name+' linked TU')
                else:
                    same(path=='/var/tmp/oi-gpu.native/drm/'+key,name+' shared object')
        same('|n150_test_attach' in (shadow/name/'nm.txt').read_text(),name+' marker')
        imp = set((root/(name+'-imports.txt')).read_text().splitlines())
        def external(folder):
            rows = (folder/name/'elfdump-r.txt').read_text().splitlines()
            return Counter((w[0],w[3],w[4]) for w in map(str.split,rows)
                           if len(w)>=5 and w[0].startswith('R_AMD64_') and w[4] in imp)
        old_rels,new_rels = external(root),external(shadow)
        same(old_rels and new_rels and {x[2] for x in old_rels}=={x[2] for x in new_rels},
             name+' imported relocation targets')
        row['external_relocations'] = dict(before=sum(old_rels.values()),after=sum(new_rels.values()),
                                           removed=sorted((old_rels-new_rels).items()),
                                           added=sorted((new_rels-old_rels).items()))
    return dict(control=result,reference=comparison,candidate=candidate)


if __name__ == '__main__':
    if len(sys.argv)!=7:
        sys.exit('replay.py EVIDENCE OUTPUTS R4_EVIDENCE SHA RUN ATTEMPT')
    print(json.dumps(validate(*map(Path,sys.argv[1:4]),*sys.argv[4:]),sort_keys=True,indent=2))
