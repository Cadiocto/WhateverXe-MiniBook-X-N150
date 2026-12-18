"""Native artifacts, machine checks and comparison with accepted RUN003 A0."""
from pathlib import Path
import hashlib
import json
import re
import sys
import subprocess as sp

HERE = Path(__file__).resolve().parent


def need(v, msg):
    if not v:
        raise ValueError(msg)


def check_unix_layout(layout, reference, baseline):
    # Counts alone cannot detect an incorrect member offset or a type swap.
    need(len(layout)==5 and sum(len(v['bits']) for v in layout.values())==414,'unix layouts')
    need(set(layout)==set(reference),'unix type set')
    for name,row in layout.items():
        need(row==baseline.get(name),'unix vs A1: '+name)
        need(reference[name]==dict(row['bits'], **{'#size':row['bytes']}),
             'unix vs ctfdump: '+name)


def verify(path, expected):
    def body(p):
        return json.loads((path/p).read_text())
    sp.run([sys.executable,'-B',HERE.parent/'ci/verify.py','SHA256SUMS.txt'],
           cwd=path,check=True,stdout=sp.DEVNULL)
    req=body('manifest.json')
    need(req['SHA']==expected and req['REF']=='refs/heads/agent/oi-intel-n150-gpu','revision')
    status=body('status.json')
    need(req['request']['stage']==status['stage'],'stage')
    need(status['driver_load']=='NOT TESTED','driver load')
    need(status['execution']=='PASS' and status['runtime_abi']=='UNVERIFIED','status')
    for test in ('platform-source','offline-cc','offline-native','reader-tests','reader','reader-ctf',
                 'offline-sanitizers','check','lint','package','ddi-abi','hosted-drm','hosted-virtio'):
        need(status['steps'].get(test)=='0',test)
    total = 4608869 if status['stage'] in ('R4-R01','R4-R02') else 4608877
    if total==4608877:
        need(status["steps"].get("memory-tests")=="0","memory-tests")
    model=f'PASS assertions={total}, hardware=NOT_TESTED'
    guest=(path/'guest.log').read_text(errors='replace')
    host=(path/'hosted.log').read_text(errors='replace')
    need(model in guest and model in host,'C test')
    need('183, 46D4 absent, Gen12 blocked' in guest,'guard')
    passed=re.findall(r'test result: ok\. (\d+) passed; 0 failed;',host)
    need(sum(map(int,passed))==190,'host tests')
    need(status['steps'].get('drain-model')=='0','drain probe')
    drain=(path/'drain.log').read_text()
    for tag,n in [('baseline',10000),('candidate',0)]:
        need(f'{tag} post-clear entries touching users: {n}\n' in drain,tag)
    need(drain.count('test result: ok. 2 passed; 0 failed;')==3,'drain stress')
    vm=body('vm-proof.json')
    need(len(vm['ctf'])==12 and sum(len(x['bits']) for x in vm['ctf'].values())==446,'native CTF')
    baseline=json.loads((HERE.parent/'evidence'/'run004'/'baseline.json').read_text())
    need(vm['ctf']==baseline['layout'],'A1 vs VM')
    sha={Path(k).name:v for k,v in (s.split('\t') for s in (path/'providers.tsv').read_text().splitlines())}
    release=status['stage'].startswith('N4-R')
    if not release and total==4608877:
        for name in ('version-tests','version-proof','padding-tests','padding-proof'):
            need(status['steps'].get(name)=='0',name)
        from ctf_padding import PIN
        unix=body('padded-unix.json')
        need(unix['section']==PIN and unix['tail']==108394,'compressed stream')
        from abi import compare_ctf
        inventory=body('unix-sections.json')
        need([s['sha256'] for s in inventory if s['name']=='.SUNW_ctf']==[PIN],
             'unix CTF inventory')
        check_unix_layout(unix['layout'],compare_ctf.layout(path/'unix-ctf-reference.txt'),
                          baseline['layout'])
        version=body('version-proof.json')
        need(sha['unix']==version['vm_file'],'version input')
        sections=[dict(index=s['index'],bytes=s['size'],digest=s['sha256'])
                  for s in inventory if s['name']=='.data']
        need(version['data']==sections and [s['index'] for s in sections]==[1,11],'data indices')
        need(len({version['target'],version['control'],sections[-1]['digest']})==3,'distinct controls')
    if release:
        need((path/'gate-mode.txt').read_text().strip()=='non-DEBUG','mode')
        need(status['steps']['sdk-proof']=='0','non-DEBUG collector')
        for name in ('call-abi','gate-check'):
            need(status['steps'].get(name)=='0',name)
        need((path/'gate-origin.txt').read_text().strip()=='gate=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67','gate pin')
        for label in ('gate-setup','gate-uts'):
            with (path/(label+'.log')).open() as stream:
                need(stream.readline().strip()=='Build type   is  non-DEBUG',label)
        for label in ('gate-before.diff','gate-after.diff'):
            need((path/label).stat().st_size==0,label)
        for name in ('makespecvp','specfind'):
            for f in ('call.s','specfs-decls.txt'):
                need(name in (path/f).read_text(),name)
        proto=body('sdk-proof.json')
        need(set(proto)==set(vm['providers']),'sdk providers')
        for k,r in proto.items():
            need(r['sha256']==sha[k],'sdk '+k)
            sections={t['name']:t['sha256'] for t in body(k+'-sections.json')}
            need(all(sections[n]==v for n,v in r['sections'].items()),'sections')
        need(proto['genunix']['layout']==baseline['layout'],'release layouts')
        sha=json.loads((HERE.parent/'evidence/A0-R06.json').read_text())['providers']
        sha={Path(k).name:v for k,v in sha.items()}
        guest=body('boot-ref/sdk-proof.json')
        need(set(guest)==set(proto),'guest reference set')
        for k,r in guest.items():
            need(r['sha256']==sha[k],'boot '+k)
    watch={}
    for module,data in vm['providers'].items():
        need(sha[module]==data['sha'],module)
        watch[module]=data['watched']
    ins=body('inspection.json')
    need(len(ins)==6 and all(item['result']=='PASS' for item in ins.values()),'module inspection')
    return dict(sdk='non-DEBUG' if release else 'VM',SHA=expected,run=req['RUN_ID'],attempt=req['RUN_ATTEMPT'],kernel=vm['kernel'],
                model=model,hosted=sum(map(int,passed)),ctf_members=446,ctf_same_as_A1=True,
                watch=watch,vm_tools=vm['tools'],status=status,
                modules={k:v['sha256'] for k,v in ins.items()})


if __name__=='__main__':
    report=verify(Path(sys.argv[1]),sys.argv[2])
    if len(sys.argv)>3:
        before=Path(sys.argv[3])
        need(json.loads((before/'manifest.json').read_text())['RUN_ID']=='50152252293','expected A0-R06')
        cmd=[sys.executable,'-B',HERE.parent/'tools/compare_runs.py','--require-identical-modules',before,sys.argv[1]]
        comparison=json.loads(sp.check_output(cmd))
        for key in ('proto','objects','original'):
            item=comparison[key]
            need(item['unchanged']==item['counts'][0]==item['counts'][1],key)
        report['comparison']=comparison
    print(json.dumps(report,indent=2,sort_keys=True))
