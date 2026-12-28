#!/usr/bin/env python3
"""CPU-only attribution for the specific #6 snapshot. No driver loading."""
from pathlib import Path
import base64, hashlib, json, re, runpy, subprocess as sp, sys, tempfile, zipfile

if not __debug__ or len(sys.argv) not in (5,6):
    raise SystemExit('python3 -IB aux.py OI RENKU MESA IRIS6_ZIP [NEW_SHIM_LOG]')
oi,ren,mesa,z=map(lambda x:Path(x).resolve(),sys.argv[1:5])
run=oi/'gpu-n150/run012'
src=mesa/'src/gallium/drivers/iris/iris_batch.c'
here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
data=json.loads((run/'tl13/vm/account.json').read_text())
assert sha(z.read_bytes())==data['artifact_sha256']=='7119fb588c49a128b8130c64b55d2ce5cc7d2eec1c3c09a0a06e81686ae95176'
with zipfile.ZipFile(z) as ar:
    log=ar.read('iris.log').decode()
    assert ar.read('mesa').decode().split()[0]=='b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae'
def record(text):
    item,=re.findall(r'^TL13_RECORD (\S+)$',text,re.M)
    return base64.b64decode(item,validate=True)
raw=record(log)
inv=runpy.run_path(str(run/'tl12/iris/inventory.py'))
shape=inv['decode'](raw)
info=data['iris']
assert shape['sha256']==info['raw_sha256'] and shape['pages']==info['gva_pages']==725
assert info['uncovered_gva_pages']==722 and info['live_dma_evidence_pages']==0
header,bo=inv['HEADER'],inv['OBJ']
ctx=header.unpack_from(raw)[10]
obs={}
for j,o in enumerate(info['objects']):
    h,_,_,_,va,f,_,_=bo.unpack_from(raw,header.size+j*bo.size)
    size=shape['objects'][j]['pages']*4096
    assert (j,h,va%2**48,size,f)==(o['index'],o['shim_handle'],int(o['gva48'],16),4096*o['pages'],int(o['flags'],16))
    obs[h]=va,size,f
trace=ren/'experiments/run002/evidence/TL18-CROSS/trace'
for bits in [39,48]:
    text=(trace/(str(bits)+'.stderr')).read_text()
    named=re.findall(r'^\[\s*\d+\]:\s+(\d+)\s+\(\s*(\d+)\) aux-map\s+@ (0x[\da-f]+) \(.*?\s(\d+)B\)',text,re.M)
    assert len(named)==2 and named[0]==named[1]
    h,back,v,s=[int(k,0) for k in named[0]]
    assert h==back
    lines=[line.split() for line in (trace/(str(bits)+'.txt')).read_text().splitlines() if line.startswith('XBO ')]
    a=[(int(l[4],0),int(l[3]),int(l[5],0)) for l in lines if int(l[2])==h]
    assert len(a)==2 and a[0]==a[1]==(v,s,0xd8)
    print('Renku Linux Mesa trace',bits,'aux-map twice. Same numeric tuple as OI?',obs.get(h)==a[0])
    assert (obs.get(h)==a[0])==(bits==48)
    if bits==48: candidate=h
obj,=[o for o in info['objects'] if o['shim_handle']==candidate]
assert obj['shim_sha256']==sha(bytes(2**21)) and obj['pages']==512 and not obj['write_flag']
assert 'TL13_AUX ' not in log
print('OI #6 candidate BO',obj['index'],'512 pages. No direct attribution in archive. HOLD.')
def check(line):
    fields=line.strip().split()
    if len(fields)!=8 or fields[0]!='TL13_AUX' or fields[-1]!='aux-map': return False
    try: c,i,count,handle,va,size=(int(s,0) for s in fields[1:-1])
    except ValueError: return False
    return (c,i,count,handle)==(ctx,0,1,candidate) and obs.get(handle)==(va,size,0xd8)
def attribution(text):
    if record(text)!=raw: return False
    # In a clean instrumented two-pass log associate one diagnostic with each
    # EXECBUFFER2 in order. Other build stages must be kept separate.
    events=[l for l in text.splitlines() if l.startswith(('TL13_AUX','CPU shim EXECBUFFER2'))]
    return len(events)==4 and all(check(l) if i%2==0 else
        l==f'CPU shim EXECBUFFER2 #1 flags=0xc1801 context={ctx} objects=9 bytes=768 fences=1'
        for i,l in enumerate(events))
assert not attribution(log)
with tempfile.TemporaryDirectory() as d:
    w=Path(d)
    f=w/src.relative_to(mesa)
    f.parent.mkdir(parents=True)
    f.write_bytes(src.read_bytes())
    for patch in (run/'tl11/first/mesa-26.2.7.diff',here/'mesa-aux.diff'):
        sp.run(['git','apply','--include='+str(f.relative_to(w)),patch],cwd=w,check=True)
    code=f.read_text()
    start=code.index('static void\nadd_aux_map_bos_to_batch(')
    fragment=code[start:code.index('\n}',start)+2]
    assert fragment.count('TL13_AUX ')==1
    (w/'real.inc').write_text(fragment+'\n')
    sp.run(['gcc','-std=gnu11','-O1','-Wall','-Werror','-Wextra','-fsanitize=address,undefined',
            '-no-pie','-fno-sanitize-recover=all','-I'+d,here/'aux-fixture.c','-o','fixture'],cwd=w,check=True)
    line=sp.run(['./fixture'],cwd=w,capture_output=True,check=True,text=True).stderr
    assert check(line)
    entry=f'CPU shim EXECBUFFER2 #1 flags=0xc1801 context={ctx} objects=9 bytes=768 fences=1\n'
    end='TL13_RECORD '+base64.b64encode(raw).decode()+'\n'
    assert attribution((line+entry)*2+end)
    for i in range(8):
        row=line.split()
        row[i]='wrong' if i in (0,7) else str(int(row[i],0)+1)
        assert not attribution(line+entry+' '.join(row)+'\n'+entry+end)
    for text in [entry*2,line*2+entry*2,(line+entry)*3,entry+line+entry+line]:
        assert not attribution(text+end)
    sp.run(['git','apply','-R','--check',here/'mesa-aux.diff'],cwd=w,check=True)
    print('Source fragment in C fixture: 1 paired control, 8 field and 4 sequence refusals. Simulated only.')
if len(sys.argv)==6:
    assert attribution(Path(sys.argv[5]).read_text()),'Missing, altered or different trace. Review separately.'
    print('Matching two-pass CPU trace, not physical evidence. Check build provenance separately.')
