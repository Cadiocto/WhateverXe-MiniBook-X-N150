"""Reconstruct the TL09 trees in a new directory. No downloads or build."""
from pathlib import Path
import hashlib, shutil, sys, tempfile
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'tl06'))
from restore import git, require, measure_export, check_ddi
header = Path('usr/src/common/pci/pci_strings.h')
def stage(src, out):
    require(not out.exists() and not out.is_symlink() and not out.is_relative_to(src), 'new directory required')
    rows = [line.split() for line in (here/'trees.txt').read_text().splitlines()]
    require([r[0] for r in rows] == ['A0','A1','gate','ddi'], 'manifest')
    require(not any(p.is_symlink() for p in src.rglob('*')), 'unexpected link')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst = Path(tmp)/'candidate'
        for name, old, new in rows:
            d=dst/name
            shutil.copytree(src/name,d)
            require(not (d/'.git').exists(), 'export required')
            if name=='gate':
                include = (d/header).read_bytes()
                require(hashlib.sha256(include).hexdigest()=='71887bf369eb7e25cc7630eaf7392da54e1a328cab7390753dbccdea6ba91a8b', 'pci_strings')
                (d/header).unlink()
                (d/header).parent.rmdir()
                (d/header).parent.parent.rmdir()
            require(measure_export(d)[0]==old, name+' input')
            if name!='ddi':
                patch=here/(name+'.diff')
                git(d,'init','-q')
                git(d,'add','-f','.')
                require(git(d,'write-tree')==old,'modes')
                git(d,'apply','--index','--whitespace=error-all',patch)
                require(git(d,'write-tree')==new,'index')
                git(d,'apply','--cached','-R',patch)
                require(git(d,'write-tree')==old,'reverse')
                shutil.rmtree(d/'.git')
            require(measure_export(d)[0]==new, name+' output')
            if name=='gate':
                (d/header).parent.mkdir(parents=True)
                shutil.copy2(src/name/header,d/header)
            print(name, old, '->', new, 'verified',flush=True)
        check_ddi(dst)
        dst.rename(out)
if __name__=='__main__':
    stage(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).absolute())
