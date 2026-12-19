"""Extract the audited native files into a *new review directory* with no execute bits."""
from pathlib import Path
import hashlib,shutil,tarfile,tempfile,zipfile
from git11 import sha,read,require
from profiles11 import LIMIT,TARGET,policy

TREE='chuwi11.tar.xz'


def output_zip(r):
    a,=[v for v in r['artifacts'] if '-outputs-' in v['name']]
    return r['stage']+'-'+str(a['id'])+'.zip',a['digest'].removeprefix('sha256:')


def regular_files(stream,target,dest):
    checked=set()
    with tarfile.open(fileobj=stream,mode='r|xz') as t:
        for entry in t:
            key=entry.name
            require(key not in checked and entry.isfile() and not entry.mode&0o6000 and
                    key in target['files'] and not Path(key).is_absolute() and
                    '..' not in Path(key).parts and Path(key).as_posix()==key,'unsafe member '+key)
            row=target['files'][key]
            require(entry.size==row['bytes'] and row['mode']==oct(entry.mode) and
                    row['path']==str(TARGET/key),'inventory '+key)
            f=dest/key
            f.parent.mkdir(parents=True,exist_ok=True)
            with f.open('xb') as out,t.extractfile(entry) as src:
                shutil.copyfileobj(src,out,1024*1024)
            f.chmod(0o600)
            require(f.stat().st_size==entry.size and sha(f)==row['sha256'],'digest '+key)
            checked.add(key)
    require(checked==set(target['files']),'tree incomplete')


def unpack(root,parent):
    target=read(root/'profiles/chuwi.json')
    require(target['limit']==LIMIT and target['prefix']==str(TARGET) and
            target['hardware']=='NOT TESTED' and not target['blocked'],'release gate')
    policy(target['files'],target['env'],target['defaults'],target['abi'])
    runs=read(root/'gpu-n150/evidence/run011/actions.json')
    record,=[x for x in runs if x['stage']==target['stage'] and x['run'][3]=='success'
             and x['sha']==target['build_sha'] and x['id']==target['run']]
    name,digest=output_zip(record)
    arch=root/'chuwi'/name
    require(sha(arch)==digest and name==target['container'],'CI SHA')
    review=Path(tempfile.mkdtemp(prefix='Chuwi-OFFLINE-',dir=parent))
    try:
        (review/'HOLD.txt').write_bytes((root/'chuwi/HOLD.txt').read_bytes())
        dest=review/TARGET.relative_to('/')
        with zipfile.ZipFile(arch) as a:
            require(a.namelist().count(TREE)==1,'native archive')
            with a.open(TREE) as f:
                require(hashlib.file_digest(f,'sha256').hexdigest()==target['archive'],'tree SHA')
            with a.open(TREE) as f:
                regular_files(f,target,dest)
        (dest/'var/xkb').mkdir(parents=True,mode=0o700)
        files={str(f.relative_to(dest)) for f in dest.rglob('*') if f.is_file()}
        require(files==set(target['files']),'staged list')
        return review
    except BaseException:
        shutil.rmtree(review)
        raise


if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]
    print(LIMIT,unpack(root,root.parent))
