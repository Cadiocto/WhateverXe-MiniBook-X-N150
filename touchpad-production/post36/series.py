"""Keep P1..36 and its original independent gate intact. Recheck in guest."""
import importlib.util
import subprocess as sp
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
P=HERE.parent
spec=importlib.util.spec_from_file_location('anchor',P/'lane-b/candidate.py')
anchor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(anchor)
require=anchor.require
digest=anchor.digest
NAME='SHA256SUMS-PATCH-SERIES-0001-0040.txt'
SHA='b157e8b8bdb8fdb726ceea04dfa729ff0d5b98af18486f6966f2dc9bffede0e2'
LOG='04-exact-target-replay-0001-0040.patch-application.log'
DRIVER=Path('usr/src/uts/intel/tp_iichid')

def series():
    helper,old=anchor.series()
    m=P/'patches'/NAME
    require(digest(m)==SHA and m.read_bytes().startswith((P/'patches'/anchor.NAME).read_bytes()),'P36 prefix')
    helper.MANIFEST_NAME=NAME
    helper.REQUIRED_SERIES_COUNT=40
    return helper,helper.load_series(P)

def inventory(target,overlay=False):
    expected=(HERE/'result.sha256').read_text().splitlines()
    require(len(expected)==52 and [l.split()[1] for l in expected]==
            [l.split()[1] for l in (P/'lane-b/result.sha256').read_text().splitlines()],'inventory')
    for line in expected:
        h,n=line.split()
        if not overlay or n.startswith(str(DRIVER)+'/'):
            require(not (target/n).is_symlink() and digest(target/n)==h,n)
    print('OVERLAY=PASS' if overlay else 'EXACT_OUTPUT_52=PASS')

def main(mode,root,log):
    root,log=Path(root).resolve(),Path(log).resolve()
    helper,rows=series()
    anchor.identity(root)
    expected=['PASS %04d/%s/%s'%(r.number,r.origin,r.filename) for r in rows]
    if mode=='replay':
        helper.replay(root,P,log)
    elif mode=='extend':
        anchor.files(root)
        old=(log.parent/LOG.replace('0040','0036')).read_text().splitlines()
        require([l for l in old if l.startswith('PASS ')]==expected[:36] and
                old[-1]=='PATCH_SERIES_REPLAY=PASS','P36 log')
        with log.open('w') as stream:
            stream.write('PATCH_SERIES_COUNT=40\n'+'\n'.join(expected[:36])+'\n')
            for r in rows[36:]:
                for flags in (['--check'],[]):
                    helper.run(['git','apply',*flags,str(r.path)],root,stream,'APPLY',r)
                helper.run(['git','diff','--check'],root,stream,'DIFF',r)
                stream.write(expected[r.number-1]+'\n')
            inventory(root)
            stream.write('PATCH_SERIES_REPLAY=PASS\n')
    else:
        require(mode=='verify',mode)
    inventory(root)
    sp.run(['git','diff','--check'],cwd=root,check=True)
    lines=log.read_text().splitlines()
    require([l for l in lines if l.startswith('PASS ')]==expected and
            lines[-1]=='PATCH_SERIES_REPLAY=PASS' and 'PATCH_SERIES_COUNT=40' in lines,
            'exact replay order')
    print('P40_REPLAY=PASS',SHA)

if __name__=='__main__':
    main(*sys.argv[1:])
