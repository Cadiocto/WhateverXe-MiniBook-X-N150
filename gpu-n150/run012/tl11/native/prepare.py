"""Generate verified profile inputs. No build, activation, runner or installation."""
from pathlib import Path
import argparse, sys, tempfile, subprocess as sp, hashlib, json, shutil
v=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(v))
from stage import stage, require, measure_export, git, check_ddi
gate='c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'
defines='-DNPE_PCI_LIFETIME_AUDIT -DIMMU_PCI_CONTEXT_AUDIT -DIMMU_NPE_RETIRE'
pci='-DLKPI_NPE_RETIRE -DLKPI_NPE_CHECKED_FREE'
lkpi=['i_ddi_npe_buffer_v1','i_ddi_npe_bar_v1','i_ddi_npe_retire_v2','i_ddi_npe_dma_free_checked','i_ddi_npe_data_v1','i_ddi_npe_view_v1']
drm=['i_ddi_npe_map_as_v1','i_ddi_npe_unload_v1']
rootnex=lkpi[:3]+[lkpi[4],lkpi[5],'i_ddi_npe_offer_v1','i_ddi_npe_isolate_v1',
    'immu_retire_batch','immu_retire_confirm','immu_isolate_batch','immu_qinv_exclude']
genunix=drm+[lkpi[3],'i_ddi_npe_retire_pin_locked','i_ddi_npe_detach_held']
private=['lkpi_npe_dormant','lkpi_npe_prepare','lkpi_npe_accept','lkpi_npe_cancel',
    'lkpi_npe_drain_command','lkpi_npe_data_alloc','lkpi_npe_data_discard','lkpi_npe_gem_current','lkpi_npe_gem_visit','lkpi_npe_gem_collect',
    'lkpi_npe_bind','lkpi_npe_unbind','lkpi_npe_probe','lkpi_npe_probe_check3','lkpi_npe_probe_owner','lkpi_npe_submit','lkpi_npe_shutdown','lkpi_npe_quiesce','lkpi_npe_probe_epoch','lkpi_npe_unbinding','lkpi_npe_cutoff','lkpi_npe_remove_result','lkpi_npe_receipt_v1','lkpi_npe_snapshot_v1']
loader=['mod_hold_dev_by_major','mod_rele_dev_by_major']
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

# These files are outside the small TL06 Gate manifest. Only the full paired
# input gains the owner. A source-less draft cannot be used to build the SDK.
CONSOLE={
    'usr/src/uts/intel/io/vgatext/vgatext.c':'b18a3707176034e42837f041bd0702fdf3ac3a65',
    'usr/src/uts/intel/vgatext/Makefile':'a5da63654f4df5982b5b9679b98efffd2dfc7cf2',
}


def stage_console(source,dst,overlay):
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        tmp=Path(tmp)
        git(tmp,'init','-q')
        for path,sha in CONSOLE.items():
            src=source/path
            require(src.is_file() and not src.is_symlink() and src.resolve().is_relative_to(source)
                    and git(source,'hash-object','--no-filters',src)==sha,'pinned console '+path)
            (tmp/path).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,tmp/path)
        git(tmp,'add','-f','.')
        before=git(tmp,'write-tree')
        patch=v/'iommu/console.diff'
        git(tmp,'apply','--index','--whitespace=error-all',patch)
        owner=v.parent/'tl12/owner/owner.diff'
        git(tmp,'apply','--index','--whitespace=error-all',owner)
        bar=v.parent/'tl13/platform/bar-console.diff'
        git(tmp,'apply','--index','--whitespace=error-all',bar)
        session=v.parent/'tl13/platform/session.diff'
        console=tmp/'usr/src/uts/intel/io/vgatext/vgatext.c'
        require(digest(console)=='f01a6884272c70b05828c30b035ba20bfc454514f6802ed4407adf67c11a4fe6', 'session preimage')
        git(tmp,'apply','--index','--unidiff-zero','--whitespace=error-all',session)
        require(digest(console)=='58705eb98ae4b776aa07dd85f7cb1b54119c7f3467813b450971a28718e1cb74', 'session source')
        preopen=v.parent/'tl13/platform/preopen.diff'
        git(tmp,'apply','--index','--unidiff-zero','--whitespace=error-all',preopen)
        require(digest(console)=='72aa399f234c2f2c2791bff0e6daa9343ca8cd8f22e07fd9884ddd6ef01059d6', 'preopen source')
        valid=v.parent/'tl13/platform/valid.diff'
        git(tmp,'apply','--index','--unidiff-zero','--whitespace=error-all',valid)
        require(digest(console)=='7b8b9c5e88059f4c1f721421b204d54c6a42420484e224e6da262dcf6553450f', 'post-valid source')
        # gfxp_fb.h imports sys/framebuffer.h from the i86pc include root.
        # Keep the extra path in the private console only.
        makefile=(tmp/'usr/src/uts/intel/vgatext/Makefile').read_text().splitlines()
        require(makefile.count('VGATEXT_FLAGS_yes = -DNPE_VGATEXT_OWNER -I$(UTSBASE)/i86pc')==1
                and (source/'usr/src/uts/i86pc/sys/framebuffer.h').is_file(),
                'private vgatext framebuffer headers')
        require(set(git(tmp,'diff','--cached','--name-only',before).splitlines())==set(CONSOLE),
                'console paths')
        git(tmp,'apply','--cached','--unidiff-zero','-R',valid)
        git(tmp,'apply','--cached','--unidiff-zero','-R',preopen)
        git(tmp,'apply','--cached','--unidiff-zero','-R',session)
        git(tmp,'apply','--cached','-R',bar)
        git(tmp,'apply','--cached','-R',owner)
        git(tmp,'apply','--cached','-R',patch)
        require(git(tmp,'write-tree')==before,'console reverse')
        for path,sha in CONSOLE.items():
            target=dst/path
            require(not target.exists() and not (tmp/path).is_symlink(),'console target')
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(tmp/path,target)
            overlay[path]=[sha,digest(target)]


def prepare(base,out,profile,source=None):
    require(not out.exists() and not out.is_symlink() and not out.is_relative_to(base),'new output directory')
    rows=[line.split() for line in (v/'trees.txt').read_text().splitlines()]
    result={'pin':gate,'profile':profile,'inputs':{k:c for k,b,c in rows},
            'native_executed':False,'overlay':{},'units':{'A0':[158,292],'A1':[165,299]}}
    special=profile=='paired'
    result['gate_cppflags']=defines if special else ''
    result['symbols']={'linuxkpi':private if special else [],
        'drm_core':['drm_illumos_gem_revoke_mappings','drm_illumos_npe_register'],
        'genunix':genunix if special else [],
        'rootnex':rootnex if special else [],
        'iommulib':['iommulib_npe_pin','iommulib_npe_unpin'] if special else [],
        'i915n':['i915n_check3_reserve','i915n_check3_cancel'] if special else [],
        'vgatext':['vgatext_npe_transfer','vgatext_npe_check3','vgatext_npe_service','vgatext_npe_session'] if special else [],
        'npe':['npe_display_transfer','npe_display_isolate'] if special else []}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'payload'
        stage(base,dst)
        stock=v.parent/'tl06/source/gate-blobs.sha1'
        for line in stock.read_text().splitlines():
            sha,name=line.split()
            p=dst/'gate'/name
            if source:
                require(git(source,'rev-parse','HEAD')==gate,'wrong Gate revision')
                q=source/name
                require(q.is_file() and not q.is_symlink() and q.resolve().is_relative_to(source),'path')
                require(git(source,'hash-object','--no-filters',q)==sha,'pinned Gate '+name)
            if git(dst,'hash-object','--no-filters',p)!=sha:
                result['overlay'][name]=[sha,digest(p)]
        result['gate_files_checked']=bool(source)
        if source and special:
            stage_console(source,dst/'gate',result['overlay'])
        result['units_checked']={}
        for a in ('A0','A1'):
            root=dst/a
            priv=root/'usr/src/uts/common/io/linuxkpi'
            if special:
                # The build copy alone gains profile-specific flags and mapfile
                # declarations. No absolute host SDK path enters the sources.
                flags=root/'usr/src/tools/build/gen-flags.sh'
                s=flags.read_text()
                marker='. "$HERE/flags.sh"'
                require(s.count(marker)==1,'native flag generator')
                flags.write_text(s.replace(marker,marker+'\nCPPFLAGS="${CPPFLAGS:-} '+defines+
                    '"\ncase $module in linuxkpi*) CPPFLAGS="$CPPFLAGS '+pci+'";; esac'))
                # immu_dvma.o is a member of drv/rootnex, not unix or genunix.
                # A private extern declaration alone cannot load the provider.
                link=priv/'flags.sh'
                ld=link.read_text()
                marker='LDFLAGS="-ztype=kmod -N misc/drm_core -z defs'
                require(ld.count(marker)==1,'native linuxkpi link command')
                link.write_text(ld.replace(marker,marker+' -N drv/rootnex'))
                sp.run(['sh','-n',link],check=True)
                (priv/'private.d/npe.txt').write_text(''.join(n+'\t# TL11 paired Gate only\n' for n in lkpi+loader))
                sp.run(['sh','-n',flags],check=True)
            outdir=Path(tmp)/a
            outdir.mkdir()
            sp.run(['sh',priv/'gates.sh','private',outdir],check=True)
            mp=(outdir/'private.mapfile').read_text().splitlines()
            for sym in lkpi+loader:
                require(sum(line.strip().startswith(sym+'\t') for line in mp)==int(special),'private scope '+sym)
            for f in (priv.parent/'drm/drm_core/drm_core.mapfile',
                      priv.parent.parent/'drm/drm_facade.mapfile'):
                require(f.read_text().count('drm_illumos_gem_revoke_mappings')==1,'revoke scope')
                require(f.read_text().count('drm_illumos_npe_register')==1,'private DRM scope')
            counts=[]
            for display in ('0','1'):
                data=sp.check_output(['sh',root/'usr/src/tools/build/tus.sh','i915'],
                    env={'CODEMGR_WS':str(root),'I915_DISPLAY':display,'PATH':'/usr/bin:/bin','LC_ALL':'C'},text=True).splitlines()
                require(len(set(data))==len(data),'duplicate TU')
                counts.append(len(data))
            require(counts==result['units'][a], 'TU '+a+repr(counts))
            result['units_checked'][a]=counts
        check_ddi(dst)
        result['module_trees']={a:measure_export(dst/a)[0] for a in ('A0','A1','ddi')}
        for a in ('A0','A1','ddi'):
            require((result['module_trees'][a]==result['inputs'][a]) == (not special or a=='ddi'), 'profile '+a)
        (dst/'profile.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        (dst/'inputs.sha256').write_text(''.join(digest(p)+'  '+str(p.relative_to(dst))+'\n'
            for p in sorted(dst.rglob('*')) if p.is_file()))
        dst.rename(out)
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tl10',type=Path)
    p.add_argument('new',type=Path)
    p.add_argument('profile',choices=('stock','paired'))
    p.add_argument('--c893',type=Path)
    a=p.parse_args()
    prepare(a.tl10.resolve(),a.new.absolute(),a.profile,a.c893.resolve() if a.c893 else None)
