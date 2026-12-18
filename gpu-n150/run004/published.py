"""Exercise a proposed drain change on a temporary copy only. No Cargo workspace edits."""
import argparse
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

PIN='e6fba40d9ef4ca2734993a0a17bb6745037faba499dd1eecfccbf0d940e23fe7'
SOURCE='usr/src/uts/common/io/drm/drm-core/src/published.rs'
PATCH=Path(__file__).with_suffix('.diff')
# Count admissions instead of inferring them from a timeout. No changes to the
# 50-round upstream stress test. Instrumentation has a separate binary.
INSTRUMENT="""
static ATTEMPTS: AtomicU32 = AtomicU32::new(0);

#[test]
fn post_withdraw() {
    let v = Published::<u32>::new();
    let mut x = 1u32;
    v.publish(&mut x);
    let g = v.enter().unwrap();
    let mut held = Some(g);
    let mut observed = false;
    let p = v.withdraw(|| {
        assert!(!v.is_published());
        assert_eq!(v.users.load(Ordering::SeqCst), 1);
        for _ in 0..10000 {
            assert!(v.enter().is_none());
        }
        assert_eq!(v.users.load(Ordering::SeqCst), 1);
        assert_eq!(ATTEMPTS.load(Ordering::SeqCst), EXPECTED+1);
        drop(held.take().unwrap());
        observed = true;
    });
    assert!(observed);
    assert_eq!(p, &mut x as *mut _);
    assert_eq!(v.users.load(Ordering::SeqCst), 0);
}
"""


def run(root, build):
    source=root/SOURCE
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError('published.rs pin')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'published.rs'
        path.write_bytes(raw)
        for tag, expected in [('baseline',10000),('candidate',0)]:
            if tag=='candidate':
                sp.run(['patch','--batch','--fuzz=0','-p1','-i',PATCH.resolve()],cwd=d,check=True)
            data=path.read_text()
            start='self.users.fetch_add(1, Ordering::SeqCst);'
            if data.count(start)!=1 or data[data.index(start):]!=raw.decode()[raw.decode().index(start):]:
                raise ValueError('existing count, recheck, withdraw or tests changed')
            if not build:
                continue
            probe=data.replace(start,start+' ATTEMPTS.fetch_add(1, Ordering::SeqCst);')
            (Path(d)/'probe.rs').write_text(probe+INSTRUMENT.replace('EXPECTED',str(expected)))
            def execute(*args, **kw):
                sp.run(list(args),cwd=d,timeout=90,check=True,**kw)
            execute('rustc','+1.97.1','--edition=2021','--test','probe.rs','-o','probe')
            execute('./probe','--exact','post_withdraw')
            print(tag,'post-clear entries touching users:',expected,flush=True)
        if build:
            execute('rustc','+1.97.1','--edition=2021','--test','published.rs','-o','stress')
            for n in range(3):
                print('isolated candidate stress',n+1,flush=True)
                execute('./stress')
    if source.read_bytes()!=raw:
        raise ValueError('upstream modified')
    print('published.rs unchanged',PIN)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('--rust',action='store_true')
    args=p.parse_args()
    run(args.source,args.rust)
