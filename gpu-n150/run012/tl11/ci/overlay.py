"""Apply only the verified TL11 Gate delta to the private OpenIndiana build tree."""
from pathlib import Path
import hashlib, json, shutil, subprocess as sp, sys

FLAGS = '-DNPE_PCI_LIFETIME_AUDIT -DIMMU_PCI_CONTEXT_AUDIT -DIMMU_NPE_RETIRE'


def require(test, name):
    if not test:
        raise ValueError(name)


def replace(path, needle, replacement):
    text = path.read_text()
    require(text.count(needle) == 1, str(path))
    path.write_text(text.replace(needle, replacement))


def apply(gate, pair, profile):
    data = json.loads((pair/'profile.json').read_text())
    git = ['git','-C',str(gate)]
    require(profile in ('stock','paired') and profile == data['profile']
            and data['gate_files_checked'], 'wrong profile')
    require(sp.check_output(git+['rev-parse','HEAD'],text=True).strip() ==
            data['pin'] == 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67','wrong baseline')
    sp.run(git+['diff','--exit-code','HEAD','--'],check=True)
    if profile == 'stock':
        require(not data['gate_cppflags'], 'stock flags')
        return
    require(data['gate_cppflags']==FLAGS, 'unreviewed flags')
    for path, (old, new) in data['overlay'].items():
        dst = gate/path
        src = pair/'gate'/path
        require(dst.is_file() and not dst.is_symlink() and dst.resolve().is_relative_to(gate/'usr/src/uts'),
                'overlay path '+path)
        require(sp.check_output(git+['hash-object','--no-filters',path],text=True).strip()==old,
                'overlay base '+path)
        require(hashlib.sha256(src.read_bytes()).hexdigest()==new, 'overlay input '+path)
        shutil.copyfile(src,dst)
    uts=gate/'usr/src/uts'
    replace(uts/'Makefile.uts','-Dsun -D__sun -D__SVR4','-Dsun -D__sun -D__SVR4 '+FLAGS)
    require({'usr/src/uts/intel/vgatext/Makefile','usr/src/uts/intel/io/vgatext/vgatext.c'}
            <=set(data['overlay']),'paired console')
    with (uts/'Makefile.uts').open('a') as f:
        f.write('\nNPE_VGATEXT_OWNER = yes\n')
    replace(uts/'i86pc/npe/Makefile','-Nmisc/pcie','-Nmisc/pcie -Ndrv/rootnex')
    changes=set(sp.check_output(git+['diff','--name-only','HEAD'],text=True).splitlines())
    require(changes==set(data['overlay'])|{'usr/src/uts/Makefile.uts','usr/src/uts/i86pc/npe/Makefile'},
            'unexpected changed paths')
    print(profile,len(changes),'Gate paths verified')


if __name__=='__main__':
    apply(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
