"""Finalize evidence on the host even when the VM failed."""
import datetime
import hashlib
import json
import os
from pathlib import Path

E=Path('evidence')
O=Path('outputs')
CI=Path(__file__).resolve().parent


def read(name,default=''):
    p=E/name
    return p.read_text(errors='replace').strip() if p.exists() else default


def write(folder,name,obj):
    (folder/name).write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')


def digest_file(path):
    """Streaming SHA-256 compatible with the guest's Python 3.9 runtime."""
    digest=hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda:source.read(1024*1024),b''):
            digest.update(chunk)
    return digest.hexdigest()


def seal(folder):
    files={}
    for p in sorted(folder.rglob('*')):
        if p.is_symlink():
            raise ValueError(str(p))
        if p.is_file() and p!=folder/'SHA256SUMS.txt':
            files[p.relative_to(folder).as_posix()]=digest_file(p)
    (folder/'SHA256SUMS.txt').write_text(''.join(f'{v}  {k}\n' for k,v in files.items()))


def inspect_evidence():
    """Read the inspection record without allowing a parse/read failure to abort sealing."""
    path = E/'inspection.json'
    diagnostic = None
    raw = None
    if path.is_symlink():
        diagnostic = dict(code='INSPECTION_NOT_REGULAR', message='inspection.json is a symbolic link')
    elif not path.exists():
        diagnostic = dict(code='INSPECTION_MISSING', message='required inspection.json is missing')
    elif not path.is_file():
        diagnostic = dict(code='INSPECTION_NOT_REGULAR', message='inspection.json is not a regular file')
    else:
        try:
            raw = path.read_bytes()
        except OSError as exc:
            diagnostic = dict(code='INSPECTION_READ_ERROR', message=str(exc), error_type=type(exc).__name__)
        if diagnostic is None:
            try:
                document = json.loads(raw.decode('utf-8'))
            except (UnicodeDecodeError, ValueError, RecursionError) as exc:
                diagnostic = dict(code='INSPECTION_JSON_INVALID', message=str(exc),
                                  error_type=type(exc).__name__)
            else:
                if type(document) is not dict:
                    diagnostic = dict(code='INSPECTION_NOT_OBJECT',
                                      message='inspection.json root must be a JSON object')
                elif any(type(value) is not dict or type(value.get('result')) is not str
                         for value in document.values()):
                    diagnostic = dict(code='INSPECTION_SCHEMA_INVALID',
                                      message='every inspection record must be an object with a text result')
                else:
                    return document, None
    if diagnostic is None:
        diagnostic = dict(code='INSPECTION_UNKNOWN', message='inspection.json could not be validated')
    diagnostic.update(stage=None, file='inspection.json')
    if raw is not None:
        diagnostic.update(byte_size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    else:
        diagnostic.update(byte_size=None, sha256=None)
    write(E, 'inspection-error.json', diagnostic)
    return {}, diagnostic


def main():
    E.mkdir(exist_ok=True)
    from request_input import pair,RequestError,read_request
    error=None
    request={'stage':'INVALID'}
    try:
        request=read_request(CI/'request.json')
        pair(CI/'request.json',E/'request.json')
    except RequestError as exc:
        error='REQUEST_'+str(exc)

    m={k:os.environ.get('GITHUB_'+k) for k in ['REPOSITORY','REF','SHA','RUN_ID','RUN_ATTEMPT','JOB','WORKFLOW']}
    m.update(pins=json.loads((CI/'pins.json').read_text()),request=request,
             timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
             artifacts='Evidence and output metadata only. No driver, firmware or guest binaries.')
    outcome={k:os.environ.get(k+'_OUTCOME','unknown') for k in ['PREPARE','VM','INSPECT','HOSTED']}
    guest=read('guest.exit').split('\t')
    steps=dict(line.split('\t',1) for line in (read('steps.tsv')+'\n'+read('hosted.tsv')).splitlines() if '\t' in line)
    inspection,inspection_error=inspect_evidence()
    runok=(inspection_error is None and all(x=='success' for x in outcome.values())
           and guest[:2]==['complete','0'] and read('collect.exit')=='0'
           and all(steps.get(x)=='0' for x in ['setup','install','check','lint','package','ddi-abi','uapi-rust','facade-rust','hosted-drm','hosted-virtio'])
           and len(inspection)==6 and all(isinstance(x,dict) and x.get('result')=='PASS'
                                          for x in inspection.values()))
    if request['stage']=='R12-REPLAY':
        try:
            replay=json.loads(read('RUN012-REPLAY-RESULT.json','{}'))
            baseline=json.loads(read('run011-baseline-source.json','{}'))
            package_before=read('packages-before.txt')
            package_after=read('packages-after.txt')
        except (ValueError,TypeError):
            replay={}
            baseline={}
            package_before=package_after=''
        expected_steps={'installed-tools','run012-regressions','packages-unchanged','replay-hosted'}
        runok=(not error
               and all(x=='success' for x in outcome.values())
               and guest[:2]==['replay-complete','0']
               and set(steps)==expected_steps and all(steps.get(k)=='0' for k in expected_steps)
               and baseline.get('commit')=='a40a4ea9d5807eb0521639d48c67463cc0d875b2'
               and baseline.get('tree')=='d75e05beb88b828e806740dee1b4a3fdd888075b'
               and replay.get('schema')=='OI-INTEL-N150-RUN012-REPLAY-1'
               and replay.get('stage')=='R12-REPLAY' and replay.get('overall')=='PASS'
               and replay.get('failures')==[] and package_before==package_after and bool(package_before))
        m['artifacts']='Regression evidence, model replay logs and source-only historical baseline. No GPU driver binaries, KMOD, firmware or user data.'
    if request['stage'].startswith(('R4-R','N4-R','R5-R','R6-R','R7-R','R10-K')):
        extra=['platform-source','offline-cc','offline-native','memory-tests','reader-tests','reader','reader-ctf','offline-sanitizers','drain-model']
        runok=runok and all(steps.get(k)=='0' for k in extra) and bool(read('vm-proof.json'))
    if request['stage'].startswith(('R4-R','R5-R','R6-R','R7-R','R10-K')):
        runok=runok and bool(read('version-proof.json')) and all(
            steps.get(k)=='0' for k in ['version-tests','version-proof','padding-tests','padding-proof'])
    if request['stage'].startswith('N4-R'):
        runok=runok and read('gate-mode.txt')=='non-DEBUG' and all(
            steps.get(k)=='0' for k in ['gate-check','call-abi','sdk-proof','gate-bootstrap','gate-setup','gate-uts','facade-sdk','facade-sdk-rust'])
    if request['stage'].startswith(('R5-R','R6-R','R7-R','R10-K')):
        keys=['attach-traces','resource-models','isolated-link','recheck-tree','trace-sanitizers']
        runok=runok and all(steps.get(k)=='0' for k in keys) and set(
            json.loads(read('isolated/comparison.json','{}'))) == {'headless','display'}
    if request['stage'].startswith(('R6-R','R7-R','R10-K')):
        keys=['typed-snapshots','bo-lifetime','typed-sanitizers','lifetime-sanitizers',
              'type-contract','stack-inventory']
        runok=runok and all(steps.get(k)=='0' for k in keys) and len(
            json.loads(read('stack.json','{}')))==16
        if request['stage']!='R6-R01':
            runok=runok and steps.get('staged-clients')=='0' and bool(read('clients.json'))
    if request['stage'] in ('R10-K01','R10-K02'):
        import sys
        sys.path.insert(0,str(CI.parent/'run010'))
        from tables10 import verify
        runok=(runok and not error and all(steps.get(k)=='0' for k in
               ['dispatch-controls','batch-lifetime','packages-unchanged']) and
               read('packages-before.txt')==read('packages-after.txt') and bool(read('packages-after.txt')))
        if runok:
            try:
                if request['stage']=='R10-K02':
                    from replay_k10 import validate,STEPS
                    validate(E,O)
                    ledger=(read('steps.tsv')+'\n'+read('hosted.tsv')).splitlines()
                    runok=(set(steps)==STEPS and len(ledger)==43 and set(steps.values())=={'0'} and
                           all(r.count('\t')==1 for r in ledger))
                else:
                    verify(E)
            except (ValueError,TypeError,KeyError,IndexError,OSError):
                runok=False
    if request['stage'].startswith('R7-R'):
        trials=json.loads(read('components.json','{}'))
        runok=runok and steps.get('batch-lifetime')=='0' and steps.get('components')=='0' and (
            set(trials)=={'libdrm','ninja','libva','gmmlib','media','mesa','xorg'} and
            all(trials[k]['status']=='PASS' for k in ('libdrm','ninja','libva')) and
            all(read('build-'+k+'.log') for k in trials))
    if request['stage'] in ('R7-F02','R7-F03'):
        # A disjoint qualification with its own ledger. No kernel PASS is emitted.
        user = json.loads(read('userland.json','{}'))
        keys = {'installed-tools','userland-build','packages-unchanged','userland-port-tests'}
        runok = (all(x=='success' for x in outcome.values()) and
                 guest[:2]==['userland-complete','0'] and set(steps)==keys and
                 all(x=='0' for x in steps.values()) and user.get('scope')=='USERLAND ONLY'
                 and user.get('kernel')=='NOT REBUILT' and not inspection
                 and not (E/'collect.exit').exists())
    if request['stage'] in ('R8-S01','R8-S02','R8-S03','R8-S04','R8-S05','R8-S06','R8-S07','R8-S08','R8-S09','R8-S10'):
        keys={'installed-tools','stack-build','packages-unchanged','stack-controls'}
        review=json.loads(read('r8-review.json','{}'))
        runok=(all(x=='success' for x in outcome.values()) and guest[:2]==['stack-complete','0']
               and steps==dict.fromkeys(keys,'0') and review.get('failed')==[]
               and review.get('kernel')=='NOT REBUILT' and review.get('scope')==request.get('scope')
               and not inspection and not (E/'collect.exit').exists())
    if request['stage'] in ('R10-X01','R10-X02','R10-X03','R9-U01','R9-U02','R9-U03','R9-U04','R9-U05'):
        import sys
        if request['stage'] in ('R10-X01','R10-X02','R10-X03'):
            sys.path.insert(0,str(CI.parent/'run010'))
            from inspect10 import validated
        else:
            sys.path.insert(0,str(CI.parent/'run009'))
            from inspect9 import validated
        runok=(not error and not inspection and not (E/'collect.exit').exists()
               and all(x=='success' for x in outcome.values())
               and guest[:2]==['stack-complete','0']
               and steps==dict.fromkeys(('installed-tools','stack-build',
                   'packages-unchanged','stack-controls'),'0') and validated(E,O))
    if request['stage'] in ('R11-P01','R11-P02','R11-P03','R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02'):
        import sys
        sys.path.insert(0,str(CI.parent/'run011'))
        if request['stage'].startswith('R12-'):
            sys.path.insert(0,str(CI.parent/'run012'))
            if request['stage'] in ('R12-K01','R12-K02'):from probe12 import validate
            else:from desktop12 import validate
        elif request['stage'] in ('R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02'):
            from desk_trial11 import validate
        elif request['stage']=='R11-P03':
            from witness11 import validate
        elif request['stage']=='R11-P02':
            from ips11 import validate
        else:
            from sources11 import validate
        if request['stage'].startswith('R12-K') or request['stage']=='R12-J02':
            from gate12 import gate
            inventory_ok=gate(request['stage'],E,O,validate)
        else:
            inventory_ok=(not (E/'collect.exit').exists() and all(x=='success' for x in outcome.values())
                          and validate(E)==json.loads((O/'inventory.json').read_text()))
        runok=(all(x=='success' for x in outcome.values()) and guest[:2]==['inventory-complete','0']
               and steps==dict.fromkeys(('installed-tools','inventory','packages-unchanged','inventory-controls'),'0')
               and not inspection
               and inventory_ok)
        if request['stage'].startswith(('R12-D','R12-J')):
            m['artifacts']='Private userspace DDX when present, notices and VM evidence only. No kernel module or firmware.'
        if request['stage'] in ('R12-K01','R12-K02'):
            m['artifacts']='C probes, types and compile metadata only. No KMOD, firmware or guest binaries.'
    if request['stage'] in ('R11-N01','R11-N02'):
        import sys
        sys.path.insert(0,str(CI.parent/'run011'))
        from inspect11 import validated
        m['artifacts']='OFFLINE ONLY. Private staged userland, notices and evidence. No kernel module or firmware.'
        runok=(not error and not inspection and not (E/'collect.exit').exists()
               and all(x=='success' for x in outcome.values())
               and guest[:2]==['stack-complete','0']
               and steps==dict.fromkeys(('installed-tools','stack-build',
                   'packages-unchanged','stack-controls'),'0') and validated(E,O))
        # Retain the completed, separately inventoried staging tree if the independent
        # display experiment failed. Never call this a qualified output.
        if not runok and (O/'chuwi11.tar.xz').is_file() and (O/'HOLD.txt').is_file():
            for n in ('chuwi11.tar.xz','HOLD.txt'):
                (O/n).rename(E/n)
    runok=runok and not error and inspection_error is None and not (E/'inspection-error.json').exists()
    status={'stage':request['stage'],'outcome':outcome,'steps':steps,'guest':guest,
            'collection':read('collect.exit','MISSING'),'runtime_abi':'UNVERIFIED','driver_load':'NOT TESTED',
            'execution':'PASS' if runok else 'FAIL','abi_review':'REQUIRED',
            'inspection':{'status':'PASS' if inspection_error is None else 'FAIL',
                          'records':len(inspection),
                          'diagnostic_file':None if inspection_error is None else 'inspection-error.json'}}
    if request['stage'] in ('R7-F02','R7-F03'):
        status.update(scope='USERLAND ONLY',kernel='NOT REBUILT',collection='NOT APPLICABLE')
    if request['stage'] in ('R8-S01','R8-S02','R8-S03','R8-S04','R8-S05','R8-S06','R8-S07','R8-S08','R8-S09','R8-S10'):
        status.update(scope=request.get('scope'),kernel='NOT REBUILT',collection='NOT APPLICABLE')
    if request['stage'] in ('R10-X01','R10-X02','R10-X03','R9-U01','R9-U02','R9-U03','R9-U04','R9-U05'):
        status.update(scope=request.get('scope'),kernel='NOT REBUILT',collection='NOT APPLICABLE',
                      library_test=('SEE R10 SESSION' if request['stage'] in ('R10-X01','R10-X02','R10-X03') else 'SEE R9 EVIDENCE'),hardware='NOT TESTED')
    if request['stage'] in ('R10-K01','R10-K02'):
        status.update(scope='TABLES',kernel='ISOLATED STATIC',hardware='NOT TESTED')
    if request['stage'] in ('R11-P01','R11-P02','R11-P03','R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02'):
        status.update(scope='INVENTORY ONLY',kernel='NOT REBUILT',hardware='NOT TESTED')
    if request['stage'] in ('R11-N01','R11-N02'):
        status.update(scope='PROFILES',kernel='NOT REBUILT',hardware='NOT TESTED',collection='PRIVATE USERLAND ONLY')
    if request['stage']=='R12-REPLAY':
        full=json.loads(read('RUN012-REPLAY-RESULT.json','{}'))
        status.update(scope='REGRESSION REPLAY ONLY',kernel='NOT REBUILT',hardware='NOT TESTED',collection='NOT APPLICABLE',
                      verify12_full=full.get('results',{}).get('verify12-full',{}).get('status','NOT RUN'),
                      link12_full_cli=full.get('results',{}).get('link12-full-cli',{}).get('status','NOT RUN'))
    if error:
        status['error']=error
    write(E,'status.json',status)
    (E/'STATUS.txt').write_text(json.dumps(status,indent=2)+'\n')
    # Do not dereference or silently omit a rejected non-file on sealing.
    if error=='REQUEST_NOT_REGULAR':
        raise SystemExit('seal FAIL REQUEST_NOT_REGULAR · evidence unsealed')
    m['files']={str(p.relative_to(E)):p.stat().st_size for p in E.rglob('*') if p.is_file()}
    write(E,'manifest.json',m)
    seal(E)
    if runok:
        write(O,'manifest.json',dict(sha=m['SHA'],stage=request['stage'],run=m['RUN_ID'],attempt=m['RUN_ATTEMPT'],
                                     policy=m['artifacts']))
        seal(O)
    print(status)
    if not runok:
        raise SystemExit(1)


if __name__=='__main__':
    main()
