#!/usr/bin/env python3
"""Offline-only regression qualification stage; does not build or load GPU modules."""
import hashlib,json,os,subprocess as sp,tarfile
from pathlib import Path

BASE='a40a4ea9d5807eb0521639d48c67463cc0d875b2'
TREE='d75e05beb88b828e806740dee1b4a3fdd888075b'
K02=(17350637484,'R12-K02-evidence.zip','3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c')
J02=(17354691728,'R12-J02-evidence.zip','4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce')

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def stage(root,inputs,evidence):
    root,inputs,evidence=Path(root),Path(inputs),Path(evidence)
    import tarfile
    with tarfile.open(inputs/'run011-baseline.tar','r:') as tf:
        names={m.name for m in tf.getmembers() if m.isfile()}
    return {'commit':BASE,'tree':TREE,'sha256':sha(inputs/'run011-baseline.tar'),
            'size':(inputs/'run011-baseline.tar').stat().st_size,'regular_files':len(names)}

def main():
    import sys
    root=Path(os.environ['GITHUB_WORKSPACE']).resolve()
    inputs=Path('inputs').resolve()
    evidence=Path('evidence').resolve()
    if len(sys.argv)!=1:raise SystemExit('prepare.py invokes this module with no arguments')
    baseline=inputs/'run011-baseline.tar'
    inputs.mkdir(parents=True,exist_ok=True)
    evidence.mkdir(parents=True,exist_ok=True)
    sp.run(['git','fetch','--no-tags','--depth=1','origin',BASE],cwd=root,check=True)
    commit=sp.check_output(['git','rev-parse','FETCH_HEAD'],cwd=root,text=True).strip()
    tree=sp.check_output(['git','rev-parse','FETCH_HEAD^{tree}'],cwd=root,text=True).strip()
    require((commit,tree)==(BASE,TREE),'RUN011 exact baseline commit/tree')
    paths=['gpu-n150/run004','gpu-n150/run005','gpu-n150/run006','gpu-n150/run007',
           'gpu-n150/run008','gpu-n150/run009','gpu-n150/run010','gpu-n150/run011',
           'gpu-n150/evidence/run010','gpu-n150/evidence/run011']
    with baseline.open('wb') as out:
        sp.run(['git','archive','--format=tar','--prefix=run011-baseline/',BASE,*paths],
               cwd=root,stdout=out,check=True)
    with tarfile.open(baseline,'r:') as tf:
        members=tf.getmembers()
        names={m.name for m in members if m.isfile()}
        for m in members:
            p=Path(m.name)
            require(not p.is_absolute() and '..' not in p.parts,'unsafe archive member')
            require(m.isfile() or m.isdir() or m.issym(),'unsupported archive member type')
        required={'run011-baseline/gpu-n150/run011/dsi11.py',
                  'run011-baseline/gpu-n150/run011/tl_checks.py',
                  'run011-baseline/gpu-n150/run010/timing10.py',
                  'run011-baseline/gpu-n150/run010/test_lease10.py',
                  'run011-baseline/gpu-n150/run007/test_vbt.py',
                  'run011-baseline/gpu-n150/evidence/run011/integration-sources.json'}
        require(required<=names,'baseline source archive incomplete')
    baseline_info={'status':'PASS','commit':BASE,'tree':TREE,'archive':'run011-baseline.tar',
                   'size':baseline.stat().st_size,'sha256':sha(baseline),'regular_files':len(names)}
    (evidence/'run011-baseline-source.json').write_text(json.dumps(baseline_info,sort_keys=True,indent=2)+'\n')

    artifacts=[]
    for aid,name,digest in (K02,J02):
        dest=inputs/name
        try:
            url=f'https://api.github.com/repos/Cadiocto/WhateverXe-MiniBook-X-N150/actions/artifacts/{aid}/zip'
            sp.run(['curl','--proto','=https','--proto-redir','=https','-fsSL','--retry','2',
                    '--connect-timeout','20','--max-time','300','-H',
                    'Accept: application/vnd.github+json','-o',str(dest),url],check=True)
            require(sha(dest)==digest,'Actions artifact digest '+name)
            artifacts.append({'id':aid,'name':name,'sha256':digest,'status':'AVAILABLE'})
        except Exception as e:
            dest.unlink(missing_ok=True)
            artifacts.append({'id':aid,'name':name,'status':'BLOCKED','reason':str(e)[:500]})
    (evidence/'replay-inputs.json').write_text(json.dumps(
        {'stage':'R12-REPLAY','baseline':baseline_info,'actions_artifacts':artifacts,
         'scope':'source baseline + frozen evidence only; no component build'},
        sort_keys=True,indent=2)+'\n')
    members=['run011-baseline.tar']+[x['name'] for x in artifacts if x['status']=='AVAILABLE']
    sp.run(['tar','-cf','gpu-inputs.tar','-C',str(inputs),*members],check=True)
    (evidence/'transfer.sha256').write_text(sha('gpu-inputs.tar')+'  gpu-inputs.tar\n')
    print('R12-REPLAY input bundle staged; baseline',baseline_info,'artifacts',artifacts,flush=True)

if __name__=='__main__':main()
