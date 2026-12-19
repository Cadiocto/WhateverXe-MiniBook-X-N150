"""Re-validate finished parts of U01 while requiring the original failed transfer."""
import json,sys
from pathlib import Path
import inspect9 as i
from contract import require,GPU


def check(ev):
    rows=i.load(ev/'r8-trials.json')
    report=i.audit(ev)
    require(report['failed']==['relocate'] and report==i.load(ev/i.FILE),'U01 result')
    row,log=i.desktop.read(ev,'relocate')
    require(row['rc']==1 and row['commands'][0][0]=='elfedit' and
            'elfedit: invalid option -- e' in log and 'Update the ELF header of ELF files' in log,
            'GNU tool failure')
    errors=(GPU/'evidence/run009/R9-U01-errors.log').read_text().splitlines()
    require(all(line in log+i.desktop.read(ev,'interlock')[1] for line in errors),'diagnostic')
    server=i.glx(ev,rows)
    media=i.media_review.audit(ev)
    require('graph' in media and media['elf']['drm_imports'][-1]=='drmIoctl','providers')
    return dict(status='FAIL',failed=report['failed'],glx=server,media=media,
                compatibility=i.compatibility(ev,rows),loaded='NOT TESTED')


def aborted(ev):
    """Preserve U03 observations and reject a partial or purported clean shutdown."""
    import relocate as r
    import resolve9
    import module9
    rows=i.load(ev/'r8-trials.json')
    report=i.audit(ev)
    require(report['failed']==['relocate'] and report==i.load(ev/i.FILE),'U03 result')
    row,log=i.desktop.read(ev,'relocate')
    require(row['rc'] is None and row['error']=='binding replay' and 'resolver evidence -6 ' in log and
            r.sha(ev/'r9-runtime.json')==row['runtime_sha256'],'original binding abort')
    r.editor_trace(row['commands'])
    data=i.load(ev/'r9-runtime.json')
    require('xkm' not in data and set(data['files'])==set(r.c.RUNTIME) and
            data['absent']==[str(r.ROOT/'pack9'),str(r.ROOT/'prefix')] and
            not any(k.startswith('LD_') for k in data['env']),'state at abort')
    for name,entry in data['files'].items():
        r.elf_record(name,entry)
        require(all(s.strip() in log for s in (entry['elf'],entry['dynamic'],entry['ldd']['text'])),
                'dynamic evidence '+name)
    errors=(GPU/'evidence/run009/R9-U03-errors.log').read_text().splitlines()
    require(len(errors)==3 and errors[0]==errors[1] and log.count(errors[0])==2 and
            'glsl_type_cache.users > 0' in errors[0] and errors[-1] in log,'assertion record')
    orders={}
    for k,names in r.ORDERS.items():
        result=data['startup'][k]
        lines=result['text'].splitlines()
        require(result['rc']==-6 and lines[-1]==errors[0] and result['text'].strip() in log,
                'original termination')
        opened=[s.split('\t')[1] for s in lines if s.startswith('OPEN\t')]
        require(opened==[str(resolve9.LIB/n) for n in names],'before SIGABRT '+k)
        seen=[s.split('\t')[1:] for s in lines if s.startswith('SYMBOL\t')]
        expected=[(str(resolve9.LIB/n),s) for n in names for s in r.c.API.get(n,[])]
        require([(a,b) for a,b,_ in seen]==expected,'symbol set '+k)
        orders[k]=dict(opened=len(opened),symbols=len(seen),rc=result['rc'])
    mods=module9.check(rows['server9']['elf_abi'],{**rows['xorg']['elf'],
                     'libglx.so':rows['server9']['glx']})
    require(all(s in log for s in data['bindings']),'recorded loader diagnostic')
    return dict(status='FAIL',failed=report['failed'],before_abort=orders,
                glx=i.glx(ev,rows),media=i.media_review.audit(ev),elf_modules=mods,
                compatibility=i.compatibility(ev,rows),bindings=resolve9.bound(data['bindings']),
                elf=len(data['files']),shutdown='FAIL',moved_xkb='NOT TESTED')


if __name__=='__main__':
    ev=Path(sys.argv[1])
    stage=i.load(ev/'request.json')['stage']
    test={'R9-U01':check,'R9-U03':aborted}[stage]
    print(json.dumps(test(ev),indent=2,sort_keys=True))
