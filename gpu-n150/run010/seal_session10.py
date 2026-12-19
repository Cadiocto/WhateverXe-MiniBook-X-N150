"""Recompute the session gate on copies, including internally rehashed bad logs."""
import json,sys
from pathlib import Path
from full10 import check,sha
from seal10 import exercise

CASES=('original','bad-ledger','no-hosted','no-sanitizer','bad-status','no-server2',
       'same-server','root','tcp','device','alternate','foreign-dri','foreign-gl',
       'input-abi','no-rule','missing-file','wrong-gbm','drift','wrong-layout',
       'xkm-target','xkm-byte','no-socket','symbol','extension','server-glx','indirect',
       'window-pixel','rgb','unfinished','no-config','missing-review')


def mutate(ev,out,case):
    if case=='original':return
    path=ev/'r10-session.json'
    data=json.loads(path.read_bytes())
    a,b=data['runs']
    def replace(name,before,after):
        target=ev/name
        raw=target.read_bytes()
        check(before in raw,'mutation '+case)
        target.write_bytes(raw.replace(before,after,1))
        if name in data['hashes']:
            data['hashes'][name]=sha(target)
    if case=='bad-ledger':
        replace('steps.tsv',b'stack-build\t0',b'stack-build\t1\nstack-build\t0')
    elif case=='no-hosted':(ev/'hosted.log').unlink()
    elif case=='no-sanitizer':replace('hosted.log',b'1582, individual',b'1581, individual')
    elif case=='bad-status':b['client_rc']=1
    elif case=='no-server2':data['runs'].pop()
    elif case=='same-server':b['server']=a['server']
    elif case=='root':replace('r10-2-server.uid',b'e/r/suid='+str(b['uid']).encode(),b'e/r/suid=0')
    elif case=='tcp':b['args']+=['-listen','tcp']
    elif case=='device':replace('r10-2-server.files',b'AF_UNIX',b'/dev/dri/card0\nsockname: AF_UNIX')
    elif case=='alternate':replace('r10-2-Xorg.log',b'ModulePath set to "',b'ModulePath set to "/usr/lib,')
    elif case=='foreign-dri':
        replace('r10-1-server.libs',b'/var/tmp/oi-gpu.native/components/relocated9/lib/dri/',b'/usr/lib/dri/')
    elif case=='foreign-gl':
        replace('r10-1-client.libs',b'/var/tmp/oi-gpu.native/components/relocated9/lib/libGL.',b'/usr/lib/libGL.')
    elif case=='input-abi':data['abi']['input/void_drv.so']['abi'][1]+=1
    elif case=='no-rule':data['files']['share/X11/xkb/rules/evdev']='0'*64
    elif case=='missing-file':del data['files']['bin/xkbcomp.real']
    elif case=='wrong-gbm':data['env']['GBM_BACKENDS_PATH']='/usr/lib/gbm'
    elif case=='drift':data['old_absent']=False
    elif case=='wrong-layout':
        for i in ('1','2'):replace('r10-'+i+'-generated.xkm',b'ru:2',b'us:2')
    elif case=='xkm-target':replace('r10-1-compiler.log',b'/var/xkb/',b'/tmp/')
    elif case=='xkm-byte':
        f=ev/'r10-2-generated.xkm'
        raw=f.read_bytes()
        f.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        data['hashes'][f.name]=sha(f)
    elif case=='no-socket':replace('r10-1-server.files',b'AF_UNIX',b'AF_INET')
    elif case=='symbol':replace('r10-2-client.log',b'Cyrillic_ef',b'a')
    elif case=='extension':replace('r10-2-client.log',b'EXT XTEST 1',b'EXT XTEST 0')
    elif case=='server-glx':replace('r10-1-Xorg.log',b'Initialized DRISWRAST',b'Unavailable')
    elif case=='indirect':replace('r10-2-client.log',b'direct=1',b'direct=0')
    elif case=='window-pixel':replace('r10-2-client.log',b'XGetImage magenta',b'XGetImage green')
    elif case=='rgb':replace('r10-1-client.log',b'255 0 255',b'0 0 0')
    elif case=='unfinished':replace('r10-2-client.log',b'CLOSE PASS',b'CLOSE FAIL')
    elif case=='no-config':replace('r10-1-Xorg.log',b'X.Org X Server',b'Failed to open protocol names file\nX.Org X Server')
    elif case=='missing-review':(out/'r10-review.json').unlink()
    else:raise ValueError(case)
    path.write_text(json.dumps(data,indent=2)+'\n')


def controls(ev,out):
    stage=json.loads((ev/'request.json').read_bytes())['stage']
    check(stage.startswith('R10-X'),'session only')
    return exercise(ev,out,stage,CASES,mutate,('ci','run006','run007','run008','run009','run010',
                    'evidence/run007','evidence/run008','evidence/run009','evidence/run010'))


if __name__=='__main__':
    print(json.dumps(controls(*map(Path,sys.argv[1:])),indent=2))
