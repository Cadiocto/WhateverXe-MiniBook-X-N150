"""Read-only, offline verification from the root of the extracted handoff."""
import json,re,subprocess as sp,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
from git10 import replay,BASE,PREVIOUS,check
from pack10 import REPO,BRANCH,TL,OLD,REVIEW,ROOT,sha
import replay_k10,seal10
GPU=ROOT/'gpu-n150'
RECORD=GPU/'evidence/run010'
PY=[sys.executable,'-B']
sys.path.insert(0,str(GPU/'ci'))
from request_input import read_request


def load(path):return json.loads(path.read_bytes())


def extract(archive,dest,digest):
    check(sha(archive)==digest,'ZIP SHA-256 '+archive.name)
    with ZipFile(archive) as z:
        names=z.namelist()
        check(len(names)==len(set(names)) and all(not n.startswith('/') and '\\' not in n and
              '..' not in Path(n).parts and str(Path(n))==n.rstrip('/') for n in names),'archive names')
        check(z.testzip() is None,'ZIP CRC '+archive.name)
        z.extractall(dest)


def sums(folder):
    lines=(folder/'SHA256SUMS.txt').read_text().splitlines()
    data={name:h for h,name in (r.split('  ',1) for r in lines)}
    names=[p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()]
    check(len(lines)==len(data) and sorted(names)==sorted([*data,'SHA256SUMS.txt']),'file set')
    for name,digest in data.items():
        check(sha(folder/name)==digest and not (folder/name).is_symlink(),name)
    return len(data)


def archive(root,record,a,dest):
    stage=record['stage']
    label=stage+'-'+str(a['id'])
    src=root/'evidence'/(label+'.zip')
    check(src.stat().st_size==a['size_in_bytes'] and a['name'].startswith('gpu-'+stage+'-')
          and a['name'].endswith(record['sha']+'-'+str(record['id'])+'-1'),'artifact identity')
    path=dest/label
    extract(src,path,a['digest'].removeprefix('sha256:'))
    check(sums(path)==a['n'],'artifact manifest size')
    m=load(path/'manifest.json')
    if 'SHA' in m:
        check(m['REPOSITORY']==REPO.removeprefix('https://github.com/') and
              m['REF']=='refs/heads/'+BRANCH and m['SHA']==record['sha'] and
              m['RUN_ID']==str(record['id']) and m['RUN_ATTEMPT']=='1' and
              m['request']==read_request(path/'request.json') and m['request']['stage']==stage and
              m['pins']==load(GPU/'ci/pins.json'),'request or inputs')
        check(m['files']=={p.relative_to(path).as_posix():p.stat().st_size
              for p in path.rglob('*') if p.is_file() and p not in
              [path/'manifest.json',path/'SHA256SUMS.txt']},'manifest inventory')
    else:
        check(m['sha']==record['sha'] and m['run']==str(record['id']) and
              m['stage']==stage and m['attempt']=='1','outputs')
    return path


def verify_job(root,r,tmp,prior):
    stage=r['stage']
    success=r['conclusion']=='success'
    check(r['status']=='completed' and r['attempt']==1 and r['conclusion'] in ('success','failure')
          and all(x['status']=='completed' for x in r['steps']) and
          any(x['conclusion']=='failure' for x in r['steps'])!=success,'job result')
    dirs=[archive(root,r,a,tmp) for a in r['artifacts']]
    ev,=[p for p in dirs if (p/'status.json').is_file()]
    check(len(dirs)==1+success,'output count')
    status=load(ev/'status.json')
    check(status==r['qualification'] and status['stage']==stage and
          status['execution']==('PASS' if success else 'FAIL') and
          status['hardware']==status['driver_load']=='NOT TESTED','qualification')
    log=(root/'evidence/jobs'/(stage+'-'+str(r['job'])+'.log')).read_text(errors='replace')
    check(r['sha'] in log and all(str(a['id']) in log for a in r['artifacts']),'job log identity')
    if success:
        out,=[p for p in dirs if p!=ev]
        check(all(x=='success' for x in status['outcome'].values()),'job outcomes')
    if stage=='R10-K01':
        msg='linux/bits.h: No such file or directory'
        check(not success and status['outcome']==dict(HOSTED='success',VM='success',
              PREPARE='success',INSPECT='failure') and len(status['steps'])==43 and
              set(status['steps'].values())=={'0'} and msg in log and
              msg in (ev/'inspection.log').read_text() and msg in (RECORD/'K01-inspection.log').read_text()
              and load(ev/'inspection-error.json')['code']=='TABLE_CHECK','K01 failure boundary')
    elif stage=='R10-K02':
        check(success and len(r['steps'])==12 and all(x['conclusion']=='success' for x in r['steps']),
              'K02 steps')
        replay_k10.replay(ev,out)
        check(load(ev/'tables10.json')==load(RECORD/'k02-tables.json'),'native records')
        check(seal10.controls(ev,out)==load(RECORD/'k02-seal.json'),'K02 gate controls')
        check(json.loads(sp.check_output(PY+[GPU/'run010/abi10.py',ev,prior/'evidence']))==
              load(RECORD/'kernel.json'),'static kernel')
    else:
        check(stage.startswith('R10-X') and status['kernel']=='NOT REBUILT','session boundary')
        if stage=='R10-X01':
            import x01_review
            check(not success and x01_review.review(ev)==load(RECORD/'X01-replay.json'),'X01 replay')
        if stage=='R10-X02':
            import x02_review
            check(not success and x02_review.review(ev)==load(RECORD/'X02-replay.json'),'X02 replay')
        if success:
            import inspect10
            check(inspect10.validated(ev,out),'two complete sessions')
        else:
            check(status['outcome']['INSPECT']=='failure' or status['outcome']['VM']=='failure'
                  or status['outcome']['PREPARE']=='failure' or status['outcome']['HOSTED']=='failure',
                  'retain failed attempt')
    print(stage,r['id'],status['execution'],sum(a['n'] for a in r['artifacts']),'checksums',flush=True)
    return read_request(ev/'request.json')


def main():
    check(__debug__ and sys.version_info>=(3,11),'Python 3.11+ without -O')
    print('outer SHA-256',sums(ROOT),flush=True)
    m=load(ROOT/'GIT-MANIFEST.json')
    check(m['repository']==REPO and m['branch']==BRANCH and m['review_sha256']==REVIEW
          and m['pins']==load(GPU/'ci/pins.json'),'repository')
    for name,row in m['files'].items():
        path=ROOT/name
        check(path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],name)
    replay(ROOT)
    runs=load(RECORD/'actions.json')['runs']
    check(runs==m['actions'] and [r['stage'] for r in runs]==['R10-K01','R10-K02']+
          ['R10-X%02d'%i for i in range(1,len(runs)-1)] and len(runs)>=3 and
          len({r['id'] for r in runs})==len(runs),'CI sequence')
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        prior=work/'previous'
        tl=work/'review'
        extract(ROOT/'baseline'/OLD,prior,PREVIOUS)
        extract(ROOT/'baseline'/TL,tl,REVIEW)
        base=load(prior/'GIT-MANIFEST.json')
        check(base['head']==BASE and m['history']['base_tree']==base['tree'],'accepted tree')
        check((GPU/'run010/tl_recheck.py').read_bytes()==(tl/'proof/recheck.py').read_bytes(),
              'TL program')
        check(sp.check_output(PY+[tl/'proof/recheck.py',prior])==(tl/'proof/recheck.log').read_bytes()
              ==(RECORD/'team-lead.log').read_bytes(),'TL comparison')
        sp.run(PY+[prior/'gpu-n150/run009/verify_delivery.py'],cwd=prior,check=True)
        for row in runs:
            with tempfile.TemporaryDirectory(dir=d) as item:
                req=verify_job(ROOT,row,Path(item),prior)
        check(req==read_request(GPU/'ci/request.json'),'final request')
    sp.run(PY+[GPU/'run010/regression10.py'],cwd=ROOT,check=True)
    print('RUN010 offline evidence verified. Latest native result',runs[-1]['conclusion'])


if __name__=='__main__':main()
