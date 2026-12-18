"""Report precise deltas in two clean SDKs vs the independent boot VM."""
from pathlib import Path
import json
import re
import sys
import subprocess as sp
from abi import check, SYSTEM, readelf, verify, HERE


def generated(root):
    result={}
    for line in (root/'gate-generated.sha256').read_text().splitlines():
        h,name=line.split('  ',1)
        key=name.replace('/debug32/','/obj32/').replace('/debug64/','/obj64/')
        check(key not in result,'path collision')
        result[key]=h
    return result


def extract(root,k):
    rows=json.loads((root/(k+'-sections.json')).read_text())
    # ELF has no unique name requirement. In particular, unix has two .data sections.
    sections={(r['index'],r['name']):r for r in rows}
    check(len(rows)==len(sections),'duplicate section index')
    return sections


def analysis(vm,debug,release):
    verify(debug)
    for root in (vm,release):
        sp.run([sys.executable,'-B',HERE.parent/'ci/verify.py','SHA256SUMS.txt'],cwd=root,check=True,stdout=sp.DEVNULL)
        check(json.loads((root/'status.json').read_text())['execution']=='PASS','completed CI')
    for d,label in [(debug,'DEBUG'),(release,'non-DEBUG')]:
        for n in ('gate-setup.log','gate-uts.log'):
            with (d/n).open() as stream:
                check(stream.readline().strip()=='Build type   is  '+label,n)
    keys=['gate-origin.txt','gate.env','compiler-gate.txt','versions.txt','headers-used.txt',
          'sdk.sha256','objects.sha256','proto.sha256','effective-ddi.mapfile',
          'ddi-abi-0.tsv','uapi-gcc.out','facade-sdk.out','vendor-content.json']
    same={k:(debug/k).read_bytes()==(release/k).read_bytes() for k in keys}
    a,b=generated(debug),generated(release)
    check(a.keys()==b.keys(),'generated inventory')
    changes=sorted(k for k in a if a[k]!=b[k])
    used=(release/'headers-used.txt').read_text().splitlines()
    suspects=sorted(h for h in used if Path(h).name in {Path(k).name for k in changes})
    report={'same_debug_release_inputs_and_outputs':same,'generated_normalized_paths':len(a),
            'generated_changes':changes,'changed_basenames_in_driver_deps':suspects,'providers':{}}
    for p in SYSTEM:
        ref,d,n=[readelf(x/(p+'-readelf-symbols.txt')) for x in (vm,debug,release)]
        check(ref==n,'VM and release symbols differ')
        x,y=extract(vm,p),extract(release,p)
        check(x.keys()==y.keys(),'section inventory')
        delta=[{'index':i,'name':s} for i,s in x if x[i,s]!=y[i,s]]
        report['providers'][p]=dict(equal_VM_release_exports=len(n),VM_release_section_deltas=delta,
            only_DEBUG=len(d.keys()-n.keys()),only_release=len(n.keys()-d.keys()),
            common_kind_binding_visibility_delta=sum(n[k][:3]!=d[k][:3] for k in n.keys()&d.keys()),
            common_size_delta=sum(n[k][3]!=d[k][3] for k in n.keys()&d.keys()))
    asm=(release/'call.s').read_text()
    for name in ('makespecvp','specfind'):
        check(re.search(r'movabsq\s+\$4294967297, %rdi\s+movl\s+\$4, %esi\s+jmp\s+'+name+r'\b',asm),
              'unexpected C LP64 probe')
    report['gcc_call_probe']='RDI 4294967297, ESI 4, tail jump for each specfs function'
    return report


if __name__=='__main__':
    print(json.dumps(analysis(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
