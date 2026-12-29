"""Reconstruct the TL11 trees in a new directory. No downloads or build."""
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
    interim = {n:z for n,_,z in (line.split() for line in
               (here/'kernel/base.txt').read_text().splitlines())}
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
                require(git(d,'write-tree')==interim[name],name+' intermediate')
                extra = here/('iommu/gate.diff' if name=='gate' else 'kernel/exec.diff')
                git(d,'apply','--index','--whitespace=error-all',extra)
                if name=='gate':
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/drain.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/view-gate.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'../tl13/platform/bar-gate.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'../tl13/drain/gate.diff')
                files=[]
                if name!='gate':
                    target=Path('usr/src/contrib/linux/drivers/gpu/drm/i915')
                    for f in ('kernel/i915n_guard.inc','kernel/i915n_binding.inc','kernel/i915n_check3.h','kernel/i915n_check3.inc',
                              'kernel/i915n_exec.inc','kernel/i915n_iris.inc','kernel/i915n_iris_ref.inc',
                              'first/check3_abi.h','first/check3_session.h'):
                        rel=target/Path(f).name
                        require(not (d/rel).exists(), 'unexpected file '+str(rel))
                        shutil.copyfile(here/f,d/rel)
                        files.append(str(rel))
                    git(d,'add','-f','--',*files)
                    git(d,'apply','--index','--whitespace=error-all',here/'first/followup/exec.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/payload.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/data.diff')
                    probe=[here/'iommu/probe.diff',here/'iommu'/('private-'+name+'.diff')]
                    git(d,'apply','--index','--whitespace=error-all',*probe)
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/service.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/quiesce.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/scheduler.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/halt.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/poststop.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/private.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/rust-private.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/current.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/view-lkpi.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/preemit.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/teardown.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'kernel/controller.diff')
                    git(d,'apply','--index','--whitespace=error-all',here/'iommu/collect.diff')
                    # TL12. Keep build 7 fully reversible. Use the same binary
                    # layout in i915 and LinuxKPI without a userspace ioctl there.
                    tw=here.parent/'tl12'
                    terminal=Path('usr/src/uts/common/io/linuxkpi/src')
                    headers=[str(terminal/f) for f in ('receipt.h','check3_abi.h')]
                    require(not any((d/f).exists() for f in headers),'receipt collision')
                    shutil.copyfile(tw/'stop/receipt.h',d/headers[0])
                    wire=(here/'first/check3_abi.h').read_text()
                    require(wire.count('#define DRM_IOCTL_I915_N150_CHECK3')==1,'wire definitions')
                    (d/headers[1]).write_text(wire.split('#define DRM_IOCTL_I915_N150_CHECK3')[0]+'#endif\n')
                    git(d,'add','-f','--',*headers)
                    for path in ('iris/release.diff','stop/route.diff','../tl13/vm/pins.diff','../tl13/gen12/classify.diff','../tl13/gen12/gse.diff','../tl13/gen12/reserve.diff','../tl13/iris/context.diff','../tl13/vm/pages.diff','../tl13/gen12/adln.diff','../tl13/gen12/runtime.diff'):
                        git(d,'apply','--index','--whitespace=error-all',tw/path)
                require(git(d,'write-tree')==new,name+' index')
                if files:
                    for path in ('../tl13/gen12/runtime.diff','../tl13/gen12/adln.diff','../tl13/vm/pages.diff','../tl13/iris/context.diff','../tl13/gen12/reserve.diff','../tl13/gen12/gse.diff','../tl13/gen12/classify.diff','../tl13/vm/pins.diff','stop/route.diff','iris/release.diff'):
                        git(d,'apply','--cached','-R',tw/path)
                    git(d,'rm','-q','-f','--cached','--',*headers)
                    git(d,'apply','--cached','-R',here/'iommu/collect.diff')
                    git(d,'apply','--cached','-R',here/'kernel/controller.diff')
                    git(d,'apply','--cached','-R',here/'kernel/teardown.diff')
                    git(d,'apply','--cached','-R',here/'kernel/preemit.diff')
                    git(d,'apply','--cached','-R',here/'iommu/view-lkpi.diff')
                    git(d,'apply','--cached','-R',here/'iommu/current.diff')
                    git(d,'apply','--cached','-R',here/'iommu/rust-private.diff')
                    git(d,'apply','--cached','-R',here/'kernel/private.diff')
                    git(d,'apply','--cached','-R',here/'kernel/poststop.diff')
                    git(d,'apply','--cached','-R',here/'kernel/halt.diff')
                    git(d,'apply','--cached','-R',here/'kernel/scheduler.diff')
                    git(d,'apply','--cached','-R',here/'iommu/quiesce.diff')
                    git(d,'apply','--cached','-R',here/'iommu/service.diff')
                    git(d,'apply','--cached','-R',*probe)
                    git(d,'apply','--cached','-R',here/'iommu/data.diff')
                    git(d,'apply','--cached','-R',here/'kernel/payload.diff')
                    git(d,'apply','--cached','-R',here/'first/followup/exec.diff')
                    git(d,'rm','-q','-f','--cached','--',*files)
                if name=='gate':
                    git(d,'apply','--cached','-R',here/'../tl13/drain/gate.diff')
                    git(d,'apply','--cached','-R',here/'../tl13/platform/bar-gate.diff')
                    git(d,'apply','--cached','-R',here/'iommu/view-gate.diff')
                    git(d,'apply','--cached','-R',here/'iommu/drain.diff')
                git(d,'apply','--cached','-R',extra)
                require(git(d,'write-tree')==interim[name],name+' intermediate reverse')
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
