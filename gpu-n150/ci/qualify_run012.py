#!/usr/bin/env python3
"""Offline-only RUN012 regression, TL and evidence replay inside the disposable OpenIndiana VM."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess as sp
import sys
import tarfile
import zipfile

BASELINE_COMMIT = 'a40a4ea9d5807eb0521639d48c67463cc0d875b2'
BASELINE_TREE = 'd75e05beb88b828e806740dee1b4a3fdd888075b'
K02_SHA = '3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c'
J02_SHA = '4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce'


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def write_json(path,obj):
    Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')


def command(name,args,root,logs,results,expected_rc=0):
    p=sp.run([str(x) for x in args],cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT)
    log=logs/(name+'.log')
    log.write_bytes(p.stdout)
    row={'status':'PASS' if p.returncode==expected_rc else 'FAIL',
         'returncode':p.returncode,'expected_returncode':expected_rc,
         'command':[str(x) for x in args],'log':str(log.name),
         'log_bytes':log.stat().st_size,'log_sha256':digest(log)}
    results[name]=row
    print(name,row['status'],'rc='+str(p.returncode),'log='+str(log),flush=True)
    return p


def unittest_count(output,expected,label):
    matches=list(re.finditer(rb'Ran ([0-9]+) tests in [^\n]+',output))
    need(matches,f'{label}: unittest summary missing')
    count=int(matches[-1].group(1))
    need(count==expected,f'{label}: expected {expected} tests, got {count}')
    tail=output[matches[-1].end():].strip()
    need(tail==b'OK',f'{label}: non-OK or skipped tests: '+tail.decode(errors='replace'))
    return count


def extract_baseline(archive,destination):
    destination.mkdir(parents=True,exist_ok=True)
    with tarfile.open(archive,'r:') as tf:
        members=tf.getmembers()
        for m in members:
            p=PurePosixPath(m.name)
            need(not p.is_absolute() and '..' not in p.parts,'unsafe baseline member '+m.name)
            need(m.isfile() or m.isdir() or m.issym(),'unsupported baseline member '+m.name)
            if m.issym():
                target=PurePosixPath(m.linkname)
                need(not target.is_absolute() and '..' not in target.parts,
                     'unsafe symlink '+m.name)
        tf.extractall(destination,members=members)
    root=destination/'run011-baseline'
    required=[
        root/'gpu-n150/run011/dsi11.py',
        root/'gpu-n150/run011/tl_checks.py',
        root/'gpu-n150/run010/timing10.py',
        root/'gpu-n150/run010/test_lease10.py',
        root/'gpu-n150/run007/test_vbt.py',
        root/'gpu-n150/evidence/run011/integration-sources.json'
    ]
    need(all(p.is_file() for p in required),'incomplete RUN011 baseline source archive')
    return root


def verify_action_zip(path,expected_sha,expected_count,destination):
    need(path.is_file(),'missing artifact '+path.name)
    need(digest(path)==expected_sha,'outer artifact SHA '+path.name)
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None,'ZIP CRC '+path.name)
        names=[x.filename for x in z.infolist() if not x.is_dir()]
        need(len(names)==len(set(names)),'duplicate ZIP path '+path.name)
        sums=z.read('SHA256SUMS.txt').decode('utf-8').splitlines()
        seen=set()
        for row in sums:
            h,n=row.split('  ',1)
            need(n not in seen,'duplicate checksum path '+n)
            need(hashlib.sha256(z.read(n)).hexdigest()==h,'internal SHA '+n)
            seen.add(n)
        need(len(seen)==expected_count and set(names)==seen|{'SHA256SUMS.txt'},
             'internal inventory '+path.name)
        root=destination
        root.mkdir(parents=True,exist_ok=True)
        for n in names:
            p=PurePosixPath(n)
            need(not p.is_absolute() and '..' not in p.parts,'unsafe ZIP member '+n)
        z.extractall(root)
    return {'status':'PASS','sha256':expected_sha,'internal_checksums':expected_count,
            'files':len(names),'crc':'PASS','directory':str(destination)}


def main():
    if len(sys.argv)!=4:
        raise SystemExit('usage: qualify_run012.py WORKSPACE WORK EVIDENCE')
    workspace,work,evidence=map(lambda x:Path(x).resolve(),sys.argv[1:])
    logs=evidence/'replay-logs'
    logs.mkdir(parents=True,exist_ok=True)
    results={}
    failures=[]
    source=json.loads((evidence/'run011-baseline-source.json').read_text())
    need(source['commit']==BASELINE_COMMIT and source['tree']==BASELINE_TREE,
         'wrong source baseline identity')
    baseline_tar=work/'run011-baseline.tar'
    need(digest(baseline_tar)==source['sha256'],'baseline tar SHA')
    baseline_root=extract_baseline(baseline_tar,work/'baseline-extract')
    results['baseline_source']={'status':'PASS','commit':BASELINE_COMMIT,'tree':BASELINE_TREE,
        'bytes':baseline_tar.stat().st_size,'sha256':source['sha256'],'files':source['regular_files']}

    py=sys.executable
    gcc14=command('gcc14-version',['/usr/gcc/14/bin/gcc','--version'],
                  work,logs,results)
    need(gcc14.returncode==0 and b'14.3.0' in gcc14.stdout,
         'pinned GCC14 14.3.0 unavailable')
    tables=command('run010-tables-targeted',
                   [py,'-B','-m','unittest','-v','test_tables10.Tables'],
                   workspace/'gpu-n150/run010',logs,results)
    if tables.returncode:
        failures.append('run010-tables-targeted')
    else:
        results['run010-tables-targeted']['tests']=unittest_count(
            tables.stdout,5,'run010-tables-targeted')
    regression=command('legacy-299',[py,'-B',workspace/'gpu-n150/run010/regression10.py'],
                       workspace,logs,results)
    if regression.returncode:
        failures.append('legacy-299')
    else:
        need(re.search(rb'previous 242 new 57 skipped 0',regression.stdout),
             'legacy 299 counters')
        results['legacy-299']['tests']=299

    # RUN011 retains its own historical 75-test transcript. RUN012 and the
    # two CI suites use the exact current-head TestCase.id() manifest.
    p=command('run011-75',[py,'-B','-m','unittest','discover','-v','-s',
                 workspace/'gpu-n150/run011'],workspace,logs,results)
    if p.returncode:
        failures.append('run011-75')
    else:
        results['run011-75']['tests']=unittest_count(p.stdout,75,'run011-75')

    def discovery_group(group,label,count):
        p=command(label,[py,'-B',workspace/'gpu-n150/run012/discovery12.py',
                         '--root',workspace,'--group',group],workspace,logs,results)
        if p.returncode:
            failures.append(label)
            return
        matches=re.findall(rb'^DISCOVERY_RESULT=(.*)$',p.stdout,re.M)
        need(len(matches)==1,label+': structured discovery result missing')
        data=json.loads(matches[0])
        need(data.get('status')=='PASS' and data.get('group')==group and
             data.get('expected_count')==count and data.get('discovered_count')==count and
             data.get('tests_run')==count and data.get('skipped')==0 and
             data.get('failures')==0 and data.get('errors')==0 and
             len(data.get('discovered_ids',[]))==count and
             len(set(data.get('discovered_ids',[])))==count,
             label+': exact discovery contract')
        results[label]['tests']=count
        results[label]['test_ids']=data['discovered_ids']

    discovery_group('run012','run012-27',27)
    discovery_group('actions','actions12-10',10)
    discovery_group('replay_request','replay-request-7',7)
    discovery_group('seal_diagnostics','seal-diagnostics-3',3)

    tl_script=workspace/'gpu-n150/run012/tl_005_006.py'
    baseline_tl=command('tl005006-baseline',[py,'-B',tl_script,baseline_root,'--baseline'],
                        workspace,logs,results)
    if baseline_tl.returncode:
        failures.append('tl005006-baseline')
    else:
        data=json.loads(baseline_tl.stdout)
        need(data['baseline'] is True,'TL baseline marker')
        need(data['TL-GPU-005']['cases']==54 and data['TL-GPU-005']['violations']==18,
             'TL005 baseline did not reproduce 18 violations')
        need(data['TL-GPU-005']['accepted']=={'normal':18,'adapter_cancel':0,'direct_stop':18},
             'TL005 baseline accepted counters')
        need(data['TL-GPU-006']['cases']==49 and data['TL-GPU-006']['violations']==17,
             'TL006 baseline did not reproduce 17 violations')
        results['tl005006-baseline'].update(tl005006_cases=103,
            tl005_violations=18,tl006_violations=17)

    # Re-run the historical TL003/004 checks against the exact RUN011 source tree.
    old_tl=baseline_root/'gpu-n150/run011/tl_checks.py'
    tl003=command('tl003004-baseline',[py,'-B',old_tl,baseline_root,'--expect-fixed'],
                  workspace,logs,results)
    if tl003.returncode:
        failures.append('tl003004-baseline')

    fixed_runs=[]
    for n in (1,2):
        name='tl005006-fixed-'+str(n)
        p=command(name,[py,'-B',tl_script,workspace],workspace,logs,results)
        if p.returncode:
            failures.append(name)
            continue
        data=json.loads(p.stdout)
        need(data['baseline'] is False,'fixed TL marker')
        need(data['TL-GPU-005']['cases']==54 and data['TL-GPU-005']['violations']==0,
             'TL005 fixed cases')
        need(data['TL-GPU-006']['cases']==49 and data['TL-GPU-006']['violations']==0,
             'TL006 fixed cases')
        fixed_runs.append(data)
        results[name].update(tl005_cases=54,tl006_cases=49,violations=0)
    if len(fixed_runs)==2:
        need(fixed_runs[0]==fixed_runs[1],'fixed TL replay nondeterministic')
        results['tl005006-fixed-repeatability']={'status':'PASS','identical':True,'runs':2}
    else:
        failures.append('tl005006-fixed-repeatability')

    # Full verifier is deliberately attempted only when its required historical inputs exist.
    required=[
        workspace/'SHA256SUMS.txt',
        workspace/'history/GPU-RUN011-REVIEW-RUN012-RU.zip',
        workspace/'history/RUN011-manifest.json',
        workspace/'changes/from-RUN011.patch',
        workspace/'evidence'
    ]
    missing=[str(p.relative_to(workspace)) for p in required if not p.exists()]
    if missing:
        results['verify12-full']={'status':'BLOCKED','missing':missing,
          'reason':'Required full historical package/evidence is not present in the clean repository checkout.'}
    else:
        p=command('verify12-full',[py,'-B',workspace/'gpu-n150/run012/verify12.py'],
                  workspace,logs,results)
        if p.returncode:
            failures.append('verify12-full')

    # Exact link12 CLI replay is conditional on both original Action artifacts.
    k02_zip=work/'R12-K02-evidence.zip'
    j02_zip=work/'R12-J02-evidence.zip'
    if k02_zip.is_file() and j02_zip.is_file():
        k02=verify_action_zip(k02_zip,
             '3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c',
             549,work/'R12-K02-evidence')
        j02=verify_action_zip(j02_zip,
             '4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce',
             145,work/'R12-J02-evidence')
        results['action-artifacts']={'K02':k02,'J02':j02}
        link=command('link12-full-cli',[py,'-B',workspace/'gpu-n150/run012/link12.py',
             work/'R12-K02-evidence',work/'R12-J02-evidence'],workspace,logs,results)
        if link.returncode:
            failures.append('link12-full-cli')
        else:
            expected=(workspace/'gpu-n150/evidence/run012/link-J02.json').read_bytes()
            need(link.stdout==expected,'link12 JSON byte comparison')
            results['link12-full-cli'].update(output_bytes=len(link.stdout),
                output_sha256=hashlib.sha256(link.stdout).hexdigest(),
                matches_committed_json=True)
    else:
        results['link12-full-cli']={'status':'BLOCKED',
            'missing':[str(p.name) for p in (k02_zip,j02_zip) if not p.is_file()],
            'reason':'Original immutable Actions evidence archives were not available in the staged transfer.'}

    summary={
        'schema':'OI-INTEL-N150-RUN012-REPLAY-1',
        'stage':'R12-REPLAY',
        'hardware':'NOT TESTED',
        'published':'HOLD',
        'baseline_commit':BASELINE_COMMIT,
        'baseline_tree':BASELINE_TREE,
        'counts':{
            'legacy_regression10':299,
            'run011_regressions':75,
            'legacy_total':374,
            'run012_new_regressions':26,
            'actions12_contract':10,
            'replay_request_contract':7,
            'tl005_fixed':54,
            'tl006_fixed':49,
            'tl_baseline':103
        },
        'results':results,
        'failures':failures,
        'overall':'PASS' if not failures else 'FAIL'
    }
    write_json(evidence/'RUN012-REPLAY-RESULT.json',summary)
    print(json.dumps(summary,indent=2,sort_keys=True),flush=True)
    if failures:
        raise SystemExit(1)


if __name__=='__main__':
    main()
