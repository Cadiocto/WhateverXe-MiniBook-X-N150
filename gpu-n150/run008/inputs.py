"""Private synthesis from pinned RUN007 trees and the corresponding IPS recipes."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run007'))
import focus_stage
import stage

DEPS = json.loads((HERE/'deps.json').read_text())
for key in ('portx','portmesa'):
    stage.SUBSETS[key] = sorted(set(stage.SUBSETS[key]+[
        str(Path(v['recipe']).parent) for v in DEPS.values() if v['repo']==key]))


def verify_recipes(root, *, repo=None):
    for name,pin in DEPS.items():
        if repo is not None and pin["repo"]!=repo:
            continue
        data = (root/pin['repo']/pin['recipe']).read_bytes()
        blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if pin['blob']!=blob or ('sha256:'+pin['sha256']).encode() not in data:
            raise ValueError(name+' recipe mismatch')


def mirrors(url):
    name=url.rsplit('/',1)[1]
    result=[url]
    if name.startswith('libdrm-'):
        result.extend(['https://distfiles.macports.org/libdrm/'+name,
                       'https://sources.buildroot.net/libdrm/'+name,
                       'https://deb.debian.org/debian/pool/main/libd/libdrm/'+
                       name.replace('libdrm-','libdrm_').replace('.tar.xz','.orig.tar.xz')])
    if name.endswith('.tar.xz'):
        bucket=hashlib.blake2b(name.encode()).hexdigest()[:2]
        result.append('https://distfiles.gentoo.org/distfiles/'+bucket+'/'+name)
    return result


def acquire(url,expected,log,fetch=sp.check_output):
    for source in mirrors(url):
        try:
            data=fetch(['curl','--proto','=https','--proto-redir','=https',
                        '--connect-timeout','12','--max-time','240','--retry','1','-fsSL',source])
        except sp.CalledProcessError as e:
            log.append(dict(url=source,error=e.returncode))
            continue
        if hashlib.sha256(data).hexdigest()!=expected:
            raise ValueError('digest mismatch '+source)
        log.append(dict(url=source,sha256=expected))
        return data
    raise sp.CalledProcessError(1,['no verified source',url])


def prepare(root,evidence,*,only=None):
    log=[]
    def download(url,target,digest):
        try:
            target.write_bytes(acquire(url,digest,log))
        finally:
            (evidence/'r8-downloads.json').write_text(json.dumps(log,indent=2)+'\n')
    focus_stage.prepare(root,evidence,download,only=only)
    verify_recipes(root,repo='portmesa' if only is not None else None)
    records = {}
    for key,pin in DEPS.items():
        if only is not None and key not in only:continue
        try:
            raw = acquire(pin['url'],pin['sha256'],log)
        except sp.CalledProcessError as e:
            records[key] = dict(status='UNAVAILABLE',rc=e.returncode)
            continue
        if hashlib.sha256(raw).hexdigest()!=pin['sha256']:
            raise ValueError(key+' digest')
        tmp = root/(key+'.dist')
        tmp.write_bytes(raw)
        with tarfile.open(tmp) as tar:
            for item in tar:
                if Path(item.name).parts[:1]!=(pin['root'],):
                    raise ValueError(key+' root '+item.name)
                tar.extract(item,root,filter='data')
        tmp.unlink()
        records[key] = dict(status='PINNED',**pin)
        print('R8 checked',key,pin['sha256'],flush=True)
    (evidence/'r8-downloads.json').write_text(json.dumps(log,indent=2)+'\n')
    (evidence/'r8-inputs.json').write_text(json.dumps(records,indent=2)+'\n')


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
