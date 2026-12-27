"""Check the real TL11 providers in both the VM and host artifact inspection."""
from pathlib import Path
import hashlib, json, subprocess as sp
import tl01_linkage as old

PROFILE=Path(__file__).with_name('profile.txt').read_text().strip()
PAIRED=PROFILE=='paired'
ROOT={'i_ddi_npe_'+s for s in ('buffer_v1','bar_v1','retire_v2')}
LKPI=ROOT|{'i_ddi_npe_dma_free_checked'}
DRM={'i_ddi_npe_map_as_v1','i_ddi_npe_unload_v1'}
ENTRY={'lkpi_npe_'+s for s in ('prepare','accept','cancel','dormant')}
OWNERS={
    'rootnex': ROOT|{'i_ddi_npe_offer_v1','immu_retire_batch','immu_retire_confirm'},
    'genunix': DRM|{'i_ddi_npe_dma_free_checked','i_ddi_npe_retire_pin_locked','i_ddi_npe_detach_held'},
    'npe': {'npe_display_transfer'},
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


def private_refs(table, allowed):
    found={s for s in table if s.startswith('i_ddi_npe_')}
    require(found==(allowed if PAIRED else set()),'nexus symbols '+repr(found))
    require(all(imported(table,s) for s in found),'weak or defined nexus reference')


def check(lkpi,pci,providers,report,label,manifest):
    require(label in ('A0','A1') and manifest.is_file(), 'source manifest')
    tables={k:symbols(p) for k,p in providers.items()}
    require(set(tables)=={'unix','genunix','rootnex','npe'},'provider set')
    result={'profile':PROFILE,'manifest':hashlib.sha256(manifest.read_bytes()).hexdigest(),
            'providers':{},'consumers':{}}
    for owner,names in OWNERS.items():
        for name in sorted(names):
            candidates=[k for k,t in tables.items() if any(r[5]!='UND' for r in t.get(name,()))]
            require(candidates==([owner] if PAIRED else []), name+' owners '+repr(candidates))
            if PAIRED:
                require(old.strong_func(tables[owner][name]),'provider '+name)
                result['providers'][name]=owner
    if PAIRED:
        require(imported(tables['npe'],'i_ddi_npe_offer_v1'),'npe offer')
        require(imported(tables['rootnex'],'i_ddi_npe_retire_pin_locked'),'rootnex pin')
    for path,names in ((pci,ROOT),(lkpi,LKPI)):
        t=symbols(path)
        private_refs(t,names)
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


def modules(directory):
    revoke='drm_illumos_gem_revoke_mappings'
    for name in ('drm_core','drm_helpers','drm_kms','headless','display'):
        table=symbols(directory/name)
        private_refs(table,DRM if name=='drm_core' else set())
        if name=='drm_core':
            require(old.strong_func(table.get(revoke,set())), 'missing DRM revoke export')
        if name in ('headless','display'):
            require(imported(table,revoke), name+' missing DRM revoke import')
