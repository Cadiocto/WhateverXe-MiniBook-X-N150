"""Host sanitizers, identical user-space VM probes and compile-only port types."""
from pathlib import Path
import tempfile,sys,subprocess as sp,os,json
HERE=Path(__file__).resolve().parent
GPU=HERE.parent
sys.path.insert(0,str(GPU/'run011'))
from git11 import sha,read,require
import gem11,test_dsi11 as d


def fixtures():
    for slot in range(6):
        blob=d.fixture(d.data(slot),256)
        x=d.Adapter(blob)
        require(x.chain.route.slot==slot and sum(sum(k.waits_us) for k in x.plan)==949,'Python fixture')
        yield blob
    # Fresh valid checksum and corrected outer lengths on every field mutation.
    for index,offset,value in [(0,4,39),(0,5,128),(0,21,22),(0,15,2),(1,0,6),(1,1,1),
               (2,1,0),(2,113,3),(2,193,85),(2,129,0),(2,257,16),(2,195,1),
               (3,3,0),(3,6,3),(3,10,1),(3,732,0),(4,5,1),(4,10,12),(4,15,1),
               (4,16,5),(4,20,255),(4,22,7),(4,118,3),(4,1,255),(4,6,255),
               (5,0,27),(5,6,0),(5,10,121),(5,12,0),(5,28,2)]:
        rows=d.data()
        k,raw=rows[index]
        new=bytearray(raw)
        require(new[offset]!=value,'mutation')
        new[offset]=value
        rows[index]=(k,new)
        yield d.fixture(rows,256)
    yield d.fixture(d.data()+[d.data()[0]],256)
    yield d.fixture(d.data()[:-1],256)
    yield d.fixture(d.data()+[(77,b'x')],256)
    yield d.fixture(d.data(),255)
    yield bytes(70)


def exercise(sanitize):
    result={'gem':gem11.exercise(sanitize,HERE/'gem12.c')}
    with tempfile.TemporaryDirectory() as h:
        tmp=Path(h)
        files=[]
        for i,buf in enumerate(fixtures()):
            p=tmp/str(i)
            p.write_bytes(buf)
            files.append(str(p))
        flags=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'] if sanitize else ['-m64']
        sp.run(['gcc','-std=c11','-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer',
                *flags,HERE/'panel12.c','-o',tmp/'panel'],check=True)
        result['panel']=sp.check_output([tmp/'panel',*files],timeout=45,text=True)
    return result


def guest(ev,drm,plan):
    import probe12
    raw=exercise(False)
    (ev/'portable12.json').write_text(json.dumps(raw,indent=2)+'\n')
    # Preserve the upstream private header boundary. Use the complete intel_bios
    # translation unit, appending only a static type and parser qualification.
    row,=[r for r in plan['units'] if r[0]=='display' and r[2].endswith('/intel_bios.c')]
    argv=probe12.command(row,plan['flags'])
    src=Path(argv[-3])
    dest=Path.cwd()/'bios12.c'
    dest.write_bytes(src.read_bytes()+b'\n#define OI_NATIVE12 1\n#include "panel12.h"\n')
    cmd=[*argv[:argv.index('-MD')],'-I'+str(src.parent),'-I'+str(HERE),'-c',str(dest),'-o','bios12.o']
    with (ev/'native-panel12.log').open('wb') as log:
        log.write((json.dumps(cmd)+'\n').encode())
        rc=sp.run(cmd,stdout=log,stderr=sp.STDOUT,timeout=120).returncode
    result=dict(rc=rc,original=sha(src),trial=sha(dest),panel=sha(HERE/'panel12.h'))
    if rc==0:result['object']=sha(Path('bios12.o'))
    (ev/'native-panel12.json').write_text(json.dumps(result,indent=2)+'\n')


def validate(ev):
    raw=read(ev/'portable12.json')
    require(raw==read(GPU/'evidence/run012/portable12.json'),'C trials')
    m=read(ev/'native-panel12.json')
    require(m['panel']==sha(HERE/'panel12.h'),'C source')
    return dict(**raw,native_projection='PASS' if m['rc']==0 else 'FAIL')


if __name__=='__main__':print(json.dumps(exercise(True),sort_keys=True,indent=2))
