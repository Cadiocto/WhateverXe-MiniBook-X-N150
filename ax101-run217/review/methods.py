"""Reconcile unittest definitions in Sources.zip with the full accepted replay."""
import ast, collections, re, sys, pathlib
assert __debug__
d=pathlib.Path(sys.argv[1])
root=d/'source'
def results(tag):
    body=(d/(tag+'.log')).read_text(errors='replace')
    groups=list(map(int,re.findall(r'^Ran (\d+) tests?',body,re.M)))
    assert not re.search(r'^OK \(skipped|\.\.\. skipped ',body,re.M),tag
    return groups
manifest=[]
def suite(tag, folder, stems, counts):
    names=stems.split()
    assert len(names)==len(counts)
    for n,want in zip(names,counts):
        path=pathlib.Path(folder)/'tests'/(n+'.py')
        defs=[(c.name,fn.name,fn.lineno) for c in ast.parse((root/path).read_bytes()).body
              if isinstance(c,ast.ClassDef) for fn in c.body if isinstance(fn,ast.FunctionDef)
              and fn.name.startswith('test')]
        assert len(defs)==want,(path,len(defs),want)
        assert len({(c,f) for c,f,_ in defs})==want
        for c,f,ln in sorted(defs):
            manifest.append((tag,str(path),c,f,ln))
x='ax101-run217'
p=results('package')
assert p==[53,6,25,6,25,23,3,17,12,13,35,11,38,18,19,21,31]
suite('package','ax101-run216','test_app tl_review_tests test_rc2 tl_late_connection test_rc3',p[:5])
suite('package',x,'test_manager tl12_manual_failure test_tl12_recovery tl13-platform tl13-launch test217 test_resume test_rc2 test_tl22 test_stability test_tl31 test_rc4',p[5:])
assert results('extra')==[8,5,33]*10+[29]
suite('extra',x+'/review/TL39-42','test_tl39 test_tl40',[8,5])
suite('extra',x,'tl42 test_rc5',[33,29])
assert len(manifest)==431
suite('tl52',x+'/review/TL50-52','replay_handover replay_tls',[14,9])
suite('tl52',x,'test_tl50 test_tl51 test_tl52',[18,5,4])
assert len(manifest)==481
suite('tl55',x+'/review/TL53-55','replay',[23])
suite('tl55',x,'test_tl53 test_tl53_paths test_tl54 test_tl55 test_tl55_edges',[23,7,4,6,5])
assert len(manifest)==549
suite('tl57/strict',x+'/review/TL56-57','replay',[24])
assert len(manifest)==573
assert results('tl57')==[12,7,12,7,6]
suite('tl57',x,'tl57_paths self57 test_tl57',[12,7,6])
assert len(manifest)==598
assert results('tl60')==[9,4,4]*2
suite('tl60',x,'paths60 self60 options60',[9,4,4])
assert len(manifest)==615
assert results('tl62')==[5,3,4,2]*2
suite('tl62',x,'paths62 route62 self62 late62',[5,3,4,2])
assert len(manifest)==629
assert results('tl64')==[4]*2
suite('tl64',x,'boot64',[4])
assert len(manifest)==633
assert results('tl66')==[4,6,4]*2
suite('tl66',x,'boot66 timing66 extra66',[4,6,4])
ids=[(path,c,m) for tag,path,c,m,ln in manifest]
assert len(ids)==len(set(ids))==647
for target in ['source','installer']:
    body=(d/'tl57'/'strict'/(target+'-independent.log')).read_text()
    assert '"skipped": 0' in body
    for _,_,c,m,_ in manifest[549:573]:
        assert '__main__.'+c+'.'+m+')' in body
print('index\tlog\tpath\tclass\tmethod\tline')
for i,row in enumerate(manifest,1):print(i,*row,sep='\t')
print('METHODS=647 PREVIOUS=633 EXTRA=14 DUPLICATE_IDS=0',file=sys.stderr)
