"""Reproduce the guest ledger. Missing inputs or any requested build failure stay visible."""
from pathlib import Path
import hashlib
import json
import sys
import inputs
from build import plan
from review_components import load,check,verify_sources

HERE=Path(__file__).resolve().parent


def review(ev,*,steps=None):
    scope=load(ev/'request.json')['scope']
    verify_sources(load(ev/'component-sources.json'))
    rows=load(ev/'r8-trials.json')
    check(list(rows)==(plan(scope) if steps is None else steps),'trial order')
    extras=load(ev/'r8-inputs.json')
    check(set(extras)==set(inputs.DEPS),'inputs')
    for key,pin in inputs.DEPS.items():
        rec=extras[key]
        check(rec==dict(status='PINNED',**pin) or
              (rec['status']=='UNAVAILABLE' and rec['rc']!=0),key)
    check({n:v['sha256'] for n,v in load(ev/'userland-deps.json').items()}==
          inputs.focus_stage.EXTRA,'base inputs')
    before=(ev/'packages-before.txt').read_bytes()
    check(before and before==(ev/'packages-after.txt').read_bytes(),'IPS')
    failed=[]
    for key,row in rows.items():
        raw=(ev/('r8-'+key+'.log')).read_bytes()
        check(raw and hashlib.sha256(raw).hexdigest()==row['log_sha256'],key+' digest')
        check(all(' $ '+repr(cmd)+'\n' in raw.decode(errors='replace') for cmd in row['commands']),
              key+' commands')
        ok=row['status']=='PASS'
        check(row['status'] in ('PASS','FAIL') and (row['rc']==0)==ok and
              ('error' not in row)==ok,key+' status')
        if not ok:
            failed.append(key)
            continue
        check(row['commands'],key+' empty')
        if key=='gmmlib':
            wanted={Path(p).name for p in load(HERE.parent/'evidence/run007/gmm-linux.json')['units']}
            check(len(wanted)==42 and set(row['linked'])==set(row['units'])==wanted and
                  row['objects']['libigdgmm.so.12']['symbol']=='InitializeGmm','GMM')
            check((ev/'gmm-edits.txt').read_bytes()==
                  (HERE.parent/'evidence/run007/gmm-edits.txt').read_bytes(),'GMM edits')
            check(all(n+'.o' in (ev/'gmm-link.txt').read_text() for n in wanted) and
                  len(load(ev/'gmm-compile.json'))==42,'GMM files')
        if key in ('libva','libdrm','va_x11'):
            ref=load(HERE.parent/'evidence/run007/R7-F03-components.json')[key]['objects']
            check(set(ref)==set(row['objects']),key+' libraries')
            for n,v in ref.items():
                actual=row['objects'][n]
                check(actual['symbol']==v['symbol'] and set(v['needed'])<=set(actual['needed'])
                      and len(bytes.fromhex(actual['sha256']))==32 and
                      any('SONAME' in s and s.split()[-1]==n for s in raw.decode().splitlines()),n)
    if scope=='AB' and 'desktop' not in failed:
        import desktop
        desktop.joint(ev)
    return dict(scope=scope,failed=failed,tests=len(rows),unavailable=[
        k for k,r in extras.items() if r['status']!='PINNED'],kernel='NOT REBUILT',runtime='NOT TESTED')


if __name__=='__main__':
    ev=Path('evidence')
    try:
        summary=review(ev)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        sys.exit('R8 incomplete evidence: '+str(exc))
    (ev/'r8-review.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
    if summary['failed']:
        sys.exit(1)
    Path('outputs').mkdir(exist_ok=True)
    (Path('outputs')/'r8-review.json').write_bytes((ev/'r8-review.json').read_bytes())
