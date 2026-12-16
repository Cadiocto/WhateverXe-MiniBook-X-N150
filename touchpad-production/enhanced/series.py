"""Keep P1..40 and its original independent gate intact. Recheck in guest."""
import importlib.util
import subprocess as sp
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
P=HERE.parent
spec=importlib.util.spec_from_file_location('anchor',P/'lane-b/candidate.py')
anchor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(anchor)
spec=importlib.util.spec_from_file_location('prev',P/'post36/series.py')
prev=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prev)
require=anchor.require
digest=anchor.digest
NAME='SHA256SUMS-PATCH-SERIES-0001-0045.txt'
SHA='34e771ff947db98fd1c4d8666b31df707fb27e017d007a33c3ae9ab65855931e'
LOG='04-exact-target-replay-0001-0045.patch-application.log'
DRIVER=Path('usr/src/uts/intel/tp_iichid')

def series():
    helper,old=prev.series()
    m=P/'patches'/NAME
    require(digest(m)==SHA and m.read_bytes().startswith((P/'patches'/prev.NAME).read_bytes()),'P40 prefix')
    prefix=P/'patches'/NAME.replace('0045','0043')
    require(digest(prefix)=='2b068513c9ff2e0f1b32d1937b2985ba1e1fa9e31693f9c53879d1662c130358' and
            m.read_bytes().startswith(prefix.read_bytes()),'P43 prefix')
    helper.MANIFEST_NAME=NAME
    helper.REQUIRED_SERIES_COUNT=45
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
        prev.inventory(root)
        old=(log.parent/LOG.replace('0045','0040')).read_text().splitlines()
        require([l for l in old if l.startswith('PASS ')]==expected[:40] and
                old[-1]=='PATCH_SERIES_REPLAY=PASS','P40 log')
        with log.open('w') as stream:
            stream.write('PATCH_SERIES_COUNT=45\n'+'\n'.join(expected[:40])+'\n')
            for r in rows[40:]:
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
            lines[-1]=='PATCH_SERIES_REPLAY=PASS' and 'PATCH_SERIES_COUNT=45' in lines,
            'exact replay order')
    print('P45_REPLAY=PASS',SHA)

if __name__=='__main__':
    main(*sys.argv[1:])
