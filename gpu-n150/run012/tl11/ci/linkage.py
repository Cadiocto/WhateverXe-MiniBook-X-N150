"""Check the real TL11 providers in both the VM and host artifact inspection."""
from pathlib import Path
import hashlib, json, subprocess as sp, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tl01_linkage as old

PROFILE=Path(__file__).with_name('profile.txt').read_text().strip()
PAIRED=PROFILE=='paired'
ROOT={'i_ddi_npe_'+s for s in ('buffer_v1','bar_v1','retire_v2','data_v1','view_v1')}
LKPI=ROOT|{'i_ddi_npe_dma_free_checked'}
DRM={'i_ddi_npe_map_as_v1','i_ddi_npe_unload_v1'}
CONSOLE={'lkpi_npe_'+s for s in ('prepare','accept','cancel','drain_command',
    'data_alloc', 'data_discard', 'probe_check3', 'receipt_v1', 'shutdown', 'submit')}
ENTRY=CONSOLE|{'lkpi_npe_'+s for s in ('dormant','data_alloc','data_discard','gem_current','gem_visit','gem_collect','probe','probe_check3','probe_owner','bind','unbind','submit','shutdown','quiesce','probe_epoch','unbinding','cutoff','remove_result','snapshot_v1')}
OWNERS={
    'rootnex': ROOT|{'i_ddi_npe_offer_v1','i_ddi_npe_isolate_v1','immu_retire_batch',
                    'immu_retire_confirm','immu_isolate_batch','immu_qinv_exclude'},
    'genunix': DRM|{'i_ddi_npe_dma_free_checked','i_ddi_npe_retire_pin_locked','i_ddi_npe_detach_held'},
    'npe': {'npe_display_transfer','npe_display_isolate'},
    'vgatext': {'vgatext_npe_transfer','vgatext_npe_check3','vgatext_npe_service','vgatext_npe_session'},
    'iommulib': {'iommulib_npe_pin','iommulib_npe_unpin'},
}
NEXUS_IMPORTS={
    'npe':{'i_ddi_npe_offer_v1','i_ddi_npe_isolate_v1'},
    'rootnex':OWNERS['iommulib']|{'i_ddi_npe_retire_pin_locked','i_ddi_npe_dma_free_checked'},
}
if PROFILE not in ('stock','paired'):
    raise ValueError('invalid native profile')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def symbols(path):
    require(path.is_file() and not path.is_symlink(), 'ELF '+str(path))
    lines=sp.check_output(['readelf','-Ws',str(path)],text=True,errors='replace')
    table={}
    for line in lines.splitlines():
        p=line.split()
        if len(p)>=8 and p[0].endswith(':') and p[0][:-1].isdigit():
            if p[4] in ('GLOBAL','WEAK') or p[7] in ENTRY:
                table.setdefault(p[7],set()).add(tuple(p[1:7]))
    return table


def imported(table,name):
    rows=table.get(name,set())
    return len(rows)==1 and all(r[2] in ('NOTYPE','FUNC') and
                               r[3:]==('GLOBAL','DEFAULT','UND') for r in rows)


def nexus_imports(tables):
    for consumer,names in NEXUS_IMPORTS.items():
        for sym in names:
            require(imported(tables[consumer],sym),consumer+' -> '+sym)


def private_refs(table, allowed):
    found={s for s in table if s.startswith('i_ddi_npe_')}
    require(found==(allowed if PAIRED else set()),'nexus symbols '+repr(found))
    require(all(imported(table,s) for s in found),'weak or defined nexus reference')


def console(table):
    required=CONSOLE|{'npe_display_isolate'}
    found={s for s in table if s.startswith(('lkpi_npe_', 'npe_display_'))}
    require(found==(required if PAIRED else set()),'vgatext imports '+repr(found))
    require(all(imported(table,s) for s in found),'vgatext import binding')


def console_bindings(tables,lkpi):
    """Check all strong references against modules the console can actually load."""
    t=tables['vgatext']
    console(t)
    providers={name:tables[name] for name in ('unix','genunix','gfx_private')}
    if PAIRED:
        providers.update(npe=tables['npe'],linuxkpi=lkpi)
    bindings={}
    for name,rows in t.items():
        if not any(r[3]=='GLOBAL' and r[5]=='UND' for r in rows):
            continue
        owners=[k for k,tbl in providers.items() if any(
            r[3] in ('GLOBAL','WEAK') and r[4] in ('DEFAULT','PROTECTED') and r[5]!='UND'
            for r in tbl.get(name,()))]
        require(owners,'unresolved vgatext import '+name)
        if name.startswith('gfxp_fb_'):
            require(owners==['gfx_private'],'console framebuffer owner '+name)
        if name.startswith('lkpi_npe_') or name=='npe_display_isolate':
            owner='npe' if name=='npe_display_isolate' else 'linuxkpi'
            require(owners==[owner] and old.strong_func(providers[owner][name]),
                    'console owner '+name)
        bindings[name]=owners
    require(all(s in bindings for s in ('gfxp_fb_ioctl','gfxp_fb_attach','gfxp_fb_detach')),
            'missing real console entry points')
    return bindings


def check(lkpi,pci,providers,report,label,manifest):
    require(label in ('A0','A1') and manifest.is_file(), 'source manifest')
    tables={k:symbols(p) for k,p in providers.items()}
    require(set(tables)=={'unix','gfx_private'}|set(OWNERS),'provider set')
    result={'profile':PROFILE,'manifest':hashlib.sha256(manifest.read_bytes()).hexdigest(),
            'providers':{},'consumers':{}}
    result['console']=console_bindings(tables,symbols(lkpi))
    for owner,names in OWNERS.items():
        for name in sorted(names):
            candidates=[k for k,t in tables.items() if any(r[5]!='UND' for r in t.get(name,()))]
            require(candidates==([owner] if PAIRED else []), name+' owners '+repr(candidates))
            if not PAIRED:
                require(not any(name in t for t in tables.values()),'stock reference '+name)
            if PAIRED:
                require(old.strong_func(tables[owner][name]),'provider '+name)
                result['providers'][name]=owner
    if PAIRED:
        nexus_imports(tables)
    for path,names in ((pci,ROOT),(lkpi,LKPI)):
        t=symbols(path)
        private_refs(t,names)
        for sym in ('mod_hold_dev_by_major','mod_rele_dev_by_major'):
            require(imported(t,sym) and old.strong_func(tables['genunix'].get(sym,set()))
                    if PAIRED else sym not in t, 'module reference '+sym)
        if path==lkpi:
            sym='drm_illumos_npe_register'
            require(imported(t,sym) if PAIRED else sym not in t, 'private DRM import')
        actual={k for k in t if k.startswith('lkpi_npe_') and any(r[3]=='GLOBAL' for r in t[k])}
        require(actual==(ENTRY if PAIRED else set()),'entry points '+repr(actual))
        for name in old.PCI_METHODS|actual:
            require(old.strong_func(t.get(name,set())),'missing global '+name)
        for name,owner in old.PROVIDERS.items():
            # A disabled Bus Master path can compile away its hold call.
            if name==old.HOLD and name not in t:
                continue
            require(imported(t,name) and old.strong_func(tables[owner].get(name,set())),name)
        result['consumers'][path.name]=sorted(names) if PAIRED else []
    report.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result


def drm_abi(name, table):
    """Apply one private symbol contract to native modules and Linux groups."""
    exports, imports = set(), set()
    gem = {'drm_illumos_gem_private_ready', 'drm_illumos_gem_private_finish'}
    init = 'drm_illumos_gem_private_init'
    register = 'drm_illumos_npe_register'
    revoke = 'drm_illumos_gem_revoke_mappings'
    wrappers = {'lkpi_drm_private_init', 'lkpi_drm_private_done'}
    publish = {'lkpi_pci_private_drm', 'lkpi_pci_publish_private'}
    holds = {'mod_hold_dev_by_major', 'mod_rele_dev_by_major'}
    if name == 'linuxkpi':
        exports = wrappers
        imports = {init}
        if PAIRED:
            exports = exports | ENTRY | publish
            imports |= LKPI | holds | gem | {register}
    elif name == 'drm_core':
        # The stock Rust entry is a refusal stub. Only paired C may call it.
        exports = gem | {init, register, revoke}
        if PAIRED:
            imports = DRM
    elif name in ('headless', 'display'):
        imports = wrappers | gem | {revoke}
        if PAIRED:
            exports = {'i915n_check3_reserve', 'i915n_check3_cancel'}
            if name == 'headless':
                imports |= {'lkpi_npe_gem_current', 'lkpi_npe_bind', 'lkpi_npe_unbind', 'lkpi_npe_quiesce', 'lkpi_npe_probe_epoch','lkpi_npe_probe_owner','lkpi_npe_unbinding','lkpi_npe_cutoff', 'lkpi_npe_remove_result', 'lkpi_npe_snapshot_v1'}
    else:
        require(name in ('drm_helpers', 'drm_kms'), 'unknown module '+name)
    prefixes = ('lkpi_npe_', 'i_ddi_npe_', 'drm_illumos_npe_', 'i915n_check3_',
                'drm_illumos_gem_private_', 'lkpi_drm_private_')
    single = publish | holds | {revoke}
    actual = {s for s in table if s.startswith(prefixes) or s in single}
    context = PROFILE+' '+name
    require(actual == exports | imports, context+' symbol mismatch '+
            repr(sorted(actual ^ (exports | imports))))
    for sym in sorted(exports):
        require(old.strong_func(table[sym]), context+' invalid definition '+sym)
    for sym in sorted(imports):
        require(imported(table, sym), context+' invalid import '+sym)
    return exports, imports


def lkpi_maps(root):
    """Match the two generated maps with the profile and actual Solaris ld arguments."""
    lkpi = Path('linuxkpi/obj64')
    symbols = ENTRY if PAIRED else set()
    private = LKPI | {'mod_hold_dev_by_major', 'mod_rele_dev_by_major'} if PAIRED else set()
    for name, expected in (('linuxkpi.mapfile', symbols), ('private.mapfile', private)):
        p = root/'generated'/lkpi/name
        copy = root/'objects'/lkpi/name
        require(all(f.is_file() and not f.is_symlink() for f in (p, copy)) and
                p.read_bytes() == copy.read_bytes(), 'inconsistent '+name)
        actual = []
        public = False
        for line in p.read_text().splitlines():
            if line.strip() in ('global:', 'local:', '};'):
                public = line.strip() == 'global:'
                continue
            fields = line.split()
            if fields and fields[0].startswith(('lkpi_npe_', 'i_ddi_npe_',
                                                'mod_hold_dev_by_major', 'mod_rele_dev_by_major')):
                require(public and fields[1:] == ['{', 'FLAGS', '=', 'EXTERN', '};'], 'scope '+line)
                actual.append(fields[0])
        require(sorted(actual) == sorted(expected), PROFILE+' '+name+' symbols '+repr(actual))
    rows = [json.loads(line) for line in (root/'link-maps/invocations.jsonl').read_text().splitlines()
            if line.strip()]
    for output in ('linuxkpi/obj64/linuxkpi', 'i915n/headless64/i915n', 'i915n/display64/i915n'):
        hits = [r for r in rows if r['output'].endswith('/'+root.name+'/usr/src/uts/intel/'+output)]
        require(len(hits) == 1, 'link output '+output)
        args = hits[0]['argv']
        pairs = list(zip(args, args[1:]))
        m = 'private.mapfile' if output.startswith('linuxkpi/') else 'linuxkpi.mapfile'
        path = Path(hits[0]['output']).parents[2]/lkpi/m
        require(pairs.count(('-M', str(path))) == 1 and pairs.count(('-z', 'defs')) == 1,
                'wrong map or missing -z defs for '+output)


def modules(directory):
    lkpi_maps(directory.parent)
    for name in ('linuxkpi', 'drm_core', 'drm_helpers', 'drm_kms', 'headless', 'display'):
        drm_abi(name, symbols(directory/name))


def verify_flags(path):
    rows=[line.split()[2:] for line in path.read_text().splitlines() if line.startswith('CPPFLAGS = ')]
    require(len(rows)==1,'i915n CPPFLAGS')
    for flag in ('NPE_PCI_LIFETIME_AUDIT','IMMU_PCI_CONTEXT_AUDIT','IMMU_NPE_RETIRE'):
        flags=[f for f in rows[0] if f.startswith(('-D'+flag,'-U'+flag))]
        require(flags==(['-D'+flag] if PAIRED else []),str(path)+' flag '+flag)
    print(PROFILE,'verified i915n flags',path)


if __name__=='__main__':
    import sys
    verify_flags(Path(sys.argv[1]))
