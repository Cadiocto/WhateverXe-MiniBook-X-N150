# SPDX-License-Identifier: MIT
"""Alter one copy of each required source and confirm that staging fails."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify
import module12


def test(build12,base):
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        paths=[]
        for line in (verify.HERE/'inputs.sha256').read_text().splitlines():
            digest,name=line.split('  ')
            label,rel=name.split('/',1)
            verify.write(work,name,verify.checked({'build12':build12,'base':base}[label]/rel,digest))
            paths.append(work/name)
        verify.stage(work/'build12',work/'base',work/'known')
        for f in paths:
            good=f.read_bytes()
            f.write_bytes(good+b'changed')
            try:
                verify.stage(work/'build12',work/'base',work/'unexpected')
            except ValueError as exc:
                verify.require(str(exc).startswith('input hash '),'wrong failure')
            else:
                raise AssertionError('changed file accepted')
            f.write_bytes(good)
        try:
            verify.stock(work/'known'/verify.DDX)
        except ValueError as exc:
            verify.require(str(exc).startswith('input hash '),'wrong identity failure')
        else:
            raise AssertionError('source accepted as stock image')
        print(len(paths),'changed source inputs refused. Non-stock file refused.')


def compare_original(path):
    row=verify.stock(path)
    verify.require(row['xf86version']==11905000 and row['video_abi']==[23,0] and
                   row['xorg']==[1,19,5,0] and row['module_version']==[0,1,0],
                   'unexpected ROTFB descriptor')
    for release in (11905000,11907000):
        result=module12.compare(row,[release,23<<16,module12.VIDEO])
        verify.require(result['xorg_version_equal']==(release==11905000)
                       and result['video_abi_equal'] and
                       result['runtime_compatibility']=='UNVERIFIED','comparison')
    for header in ([11907000,25<<16|2,module12.VIDEO],
                   [11907000,23<<16|1,module12.VIDEO],
                   [11907000,23<<16,'X.Org XInput driver'],
                   [11907000.0,23<<16,module12.VIDEO]):
        try:
            module12.compare(row,header)
        except ValueError:
            continue
        raise AssertionError('wrong header accepted')
    print('ELF metadata and comparison PASS. Four altered header records refused.')


if __name__=='__main__':
    if len(sys.argv) not in (3,4):
        raise SystemExit('BUILD12 BASE [archived ROTFB file]')
    test(*(Path(x) for x in sys.argv[1:3]))
    if len(sys.argv)==4:
        compare_original(Path(sys.argv[3]))
