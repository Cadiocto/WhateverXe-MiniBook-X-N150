# SPDX-License-Identifier: MIT
"""Temporary synthetic records only. No output published or used for qualification."""
from pathlib import Path
import stat
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'recovery/preflight'))
import check3_result as review

def exercise(exe,case):
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)/'check3'
        if case=='public':
            Path(work).chmod(0o755)
        if case=='occupied':
            d.mkdir()
            (d/'result.txt').write_bytes(b'prior')
        sp.run([exe,case],cwd=work,check=True,stdout=sp.DEVNULL)
        if case=='occupied':
            assert list(d.iterdir())==[d/'result.txt'] and (d/'result.txt').read_bytes()==b'prior'
            return
        if case=='public':
            assert not d.exists()
            return
        assert stat.S_IMODE(d.stat().st_mode)==0o700
        files={f.name:f.read_bytes() for f in d.iterdir()}
        assert all(stat.S_IMODE(f.stat().st_mode)==0o600 for f in d.iterdir())
        if case in ('nominal','early'):
            assert set(files)=={'frames.bin','words.bin','status.txt','result.txt'}
            args=[files[name] for name in ('result.txt','frames.bin','words.bin')]
            assert review.classify(*args)=='REVIEW_ONLY'
            assert len(args[1])==1120 and len(args[2])==12288
            assert files['status.txt']==b'primary=14 provider=0 cleanup=0 complete=1\n'
        elif case in ('busy','busy-zero','busy-io','drain','copyout'):
            assert set(files)=={'result.txt','status.txt'}
            assert review.classify(files['result.txt'])=='REFUSED'
            assert b'complete=0' in files['status.txt']
            if case=='copyout':
                assert b'primary=4 provider=14 cleanup=71 ' in files['status.txt']
        else:
            assert set(files)=={'status.txt'} and b'complete=0' in files['status.txt']

if __name__=='__main__':
    cases=('nominal early copyout busy drain occupied public deadline wrong-job '
           'foreign control wrong-stop missing word recopy finish-twice').split()
    for case in cases:
        exercise(Path(sys.argv[1]).resolve(),case)
    for subcase in ('busy-zero','busy-io'):
        exercise(Path(sys.argv[1]).resolve(),subcase)
    print(len(cases),'synthetic cases. Private export, 1120 bytes, 3072 words, failures, duplicate and busy. 2 inconsistent cleanup replies rejected. No GPU.')
