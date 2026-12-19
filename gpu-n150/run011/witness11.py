"""R11-P03. On-disk VM function bindings and isolated C exercises. No kernel module."""
from pathlib import Path
import hashlib,json,os,subprocess as sp,sys
import abi11,gem11,input11,sdk11
from git11 import read,require

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

GPU=Path(__file__).resolve().parents[1]
REC=GPU/'evidence/run011'
HEADERS=('sys/vuid_event.h','sys/vuid_wheel.h','sys/sdt.h')
PINS={'sys/vuid_event.h':'1538046a072acd26a156c44e15d2716391e098d06594b400db2b33fd1fc125b8',
      'sys/vuid_wheel.h':'0458138ffcc475b87b8bdba025b66b7c5a670284166729a1a6fc8bc835b9afe3',
      'sys/sdt.h':sdk11.SDT}


def exercise(sanitize):
    results={}
    for name,module in [('gem11',gem11),('input11',input11)]:
        results[name]=module.exercise(sanitize)
        require(results[name]==(REC/(name+'.log')).read_text(),name)
    return results


def guest(ev):
    require(sys.platform.startswith('sunos') and os.uname().version=='illumos-b566148705','wrong image')
    r=dict(files={},headers={k:sha(Path('/usr/include')/k) for k in HEADERS})
    def capture(*args):
        return sp.check_output(args,timeout=60)
    for path in abi11.KERNEL:
        f=Path('/')/path
        k=f.name
        row=r['files'][k]=dict(sha256=sha(f))
        for key,cmd in [('types',('ctfdump','-t')),('functions',('ctfdump','-f')),
                        ('symbols',('elfdump','-s'))]:
            p=ev/(k+'-control-'+key+'.txt')
            p.write_bytes(capture(*cmd,f))
            row[key]=sha(p)
    r['gcc']=capture('gcc','--version').decode().splitlines()[0]
    # Check only availability. Never load an owner app, network backend or graphical session.
    q=sp.run(['/usr/bin/python3','-I','-B','-c',
        'import importlib.util; print(importlib.util.find_spec("gi") is not None)'],capture_output=True,timeout=10)
    r['gi_import_spec']=q.stdout.strip()==b'True' if not q.returncode else None
    r['exercises']=exercise(False)
    (ev/'witness11.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print('VM C controls',r['exercises'],flush=True)


def validate(ev):
    r=read(ev/'witness11.json')
    require((ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes() and
            'system/kernel@0.5.11-2026.0.0.23356:20261103T224304Z' in (ev/'packages-before.txt').read_text(),
            'control version')
    require(r['headers']==PINS and set(r['files'])==set(abi11.PROVIDERS),'headers or kernels')
    outputs={k:(REC/(k+'.log')).read_text() for k in ('gem11','input11')}
    require(r['exercises']==outputs and read(ev/'host-c.json')==outputs,'C output mismatch')
    known=read(REC/'abi11.json')['providers']
    expected=read(REC/'sdk.json')['providers']
    comparison={}
    for k,item in r['files'].items():
        def data(name):
            path=ev/(k+'-control-'+name+'.txt')
            require(sha(path)==item[name],'input '+name)
            return path.read_text()
        # ctfdump sends its missing-parent warning on stderr. These files contain stdout only.
        raw=data('types')
        if raw.count(sdk11.WARNING):raw=sdk11.canonical(raw,k!='genunix')
        digest=hashlib.sha256(raw.encode()).hexdigest()
        require(digest==expected[k]['canonical_sha256'],'CTF dictionary '+k)
        exports,indices=abi11.exports(data('symbols'))
        sig=abi11.functions(data('functions'),indices)
        required=known[k]['signatures']
        missing=known[k]['no_signature']
        require(set(required)|set(missing)<=set(exports),'provider symbols')
        different=[name for name,row in required.items() if sig.get(name)!=row['ids']]
        comparison[k]=dict(disk_equal=item['sha256']==known[k]['file'],dictionary_equal=True,
            count=len(required),different=sorted(different),same=len(required)-len(different),
            absent_both=sorted(n for n in missing if n not in sig))
    return dict(control='23356',target='23344',comparison=comparison,headers=r['headers'],
                gi_import_spec=r['gi_import_spec'],runtime_abi='UNVERIFIED',hardware='NOT TESTED')


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='collect':
        path=Path(sys.argv[2])
        path.mkdir(parents=True,exist_ok=True)
        (path/'scope.txt').write_text('Control image, installed headers, synthetic memory only.\n')
    elif mode=='guest':guest(Path(sys.argv[2]))
    elif mode=='host':
        require(os.environ.get('ASAN_OPTIONS')=='detect_leaks=1','sanitizer setting')
        result=exercise(True)
        (Path(sys.argv[2])/'host-c.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
        print('ASan UBSan LSan',result)
    elif mode=='inspect':
        summary=validate(Path('evidence'))
        Path('outputs').mkdir(exist_ok=True)
        (Path('outputs')/'inventory.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
        print(summary)
    else:raise ValueError(mode)
