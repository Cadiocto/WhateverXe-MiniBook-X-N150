"""Static consumer evidence. No KMOD linking or execution."""
import json,re,shlex,sys,hashlib,bisect
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
GPU=HERE.parent
sys.path.insert(0,str(GPU/'run011'))
from git11 import sha,read,require
META=GPU/'evidence/run011'
BASE='/var/tmp/oi-gpu.native/'
CC='/usr/gcc/14/bin/gcc'
UNITS=HERE/'units12.json'
PICK={'drm_atomic','drm_atomic_helper','drm_atomic_uapi','drm_connector','drm_encoder','drm_framebuffer',
    'drm_vblank','drm_plane','drm_modeset_lock','drm_facade_ctf','drm_helpers_mod','drm_kms_mod',
    'intel_ddi','intel_backlight','intel_display','intel_display_driver','intel_dsi','intel_bios',
    'i915_gem','i915_gem_context','i915_gem_create','i915_gem_mman','i915_gem_execbuffer','i915_gem_wait',
    'i915_gem_userptr','i915_gem_dmabuf','i915_getparam','i915_driver','i915_request',
    'intel_timeline','intel_engine_cs','intel_ring','intel_context','i915_scheduler'}
PROFILES={'i915n/display64':'display','i915n/headless64':'headless',
          **{x+'/obj64':x for x in ('drm_kms','drm_core','drm_helpers','linuxkpi')}}


def plan(k):
    # Only independently reproducible files. No tests, generated Linux mirrors or KMOD.
    commands={};repeats=Counter()
    for line in (k/'guest.log').read_text(errors='replace').splitlines():
        if not (line.startswith(CC+' ') and ' -c ' in line and ' -o ' in line):continue
        row=shlex.split(line)
        obj=row[-1]
        if '/uts/intel/' not in obj:continue
        key='/'.join(obj.split('/uts/intel/')[1].split('/')[:2])
        if key not in PROFILES:continue
        name=PROFILES[key]
        unit=Path(row[-3]).stem
        if unit not in PICK and not unit.startswith(('lkpi_','drm_kms_','i915_illumos')):continue
        require(row[-2]=='-o' and row[-4]=='-c' and row[-3].endswith('.c'),'C invocation')
        require(row==commands.setdefault((name,unit),row),'inconsistent compile')
        repeats[name]+=1
    for m in ['display','headless']:
        commands[m,'i915_illumos']=read(k/'isolated'/m/'candidate.json')['cc']
    profiles=[];rows=[]
    for (m,unit),cmd in sorted(commands.items()):
        flags=cmd[1:-4]
        if '-MD' in flags:
            require(flags[-3:-1]==['-MD','-MF'] and flags[-1].endswith('.d'),'depfile')
            flags=flags[:-3]
        if flags[-1].startswith('-DKBUILD_BASENAME='):
            require(flags.pop()=='-DKBUILD_BASENAME="'+unit+'"','basename')
            flags.append('-DKBUILD_BASENAME="@UNIT@"')
        if flags not in profiles:profiles.append(flags)
        require(cmd[0]==CC and cmd[-3].startswith(BASE) and cmd[-1].startswith(BASE),'base')
        rows.append([m,profiles.index(flags),cmd[-3][len(BASE):],cmd[-1][len(BASE):],'-MD' in cmd])
    require(set(repeats)==set(PROFILES.values()),'module coverage')
    return dict(flags=profiles,units=rows,recorded=repeats,log=sha(k/'guest.log'),
                candidates={m:read(k/'isolated/links.json')[m]['candidate_tu'] for m in ('display','headless')})


def function_sets():
    groups=read(META/'abi11.json')['providers']
    typed={sym:col for col,r in groups.items() for sym in r['signatures']}
    missing=read(META/'gaps.json')['names']
    names={sym:'ctf' for sym in typed}
    for sym,row in missing.items():names[sym]='thunk' if row['role']=='compiler thunk' else 'declaration'
    require(Counter(names.values())==dict(ctf=207,thunk=12,declaration=14),'function groups')
    return names


def sites(symbols,relocs,watch):
    spans={}
    for line in symbols.splitlines():
        f=line.split()
        if len(f)>=9 and f[0].startswith('[') and f[3]=='FUNC' and f[7]=='.text' and int(f[2],16)>0:
            addr=int(f[1],16)
            spans.setdefault(addr,set()).add((f[8],int(f[2],16)))
    starts=sorted(spans)
    for line in relocs.splitlines():
        f=line.split()
        if len(f)<5 or not f[0].startswith('R_AMD64_') or f[4] not in watch:continue
        kind,spot,addend,sec,name=f[:5]
        offset=int(spot,16)
        n=bisect.bisect_right(starts,offset)
        owner,size,delta=None,None,None
        if sec=='.rela.text' and n and len(spans[starts[n-1]])==1:
            fun,length=next(iter(spans[starts[n-1]]))
            if offset<starts[n-1]+length:
                owner,size,delta=fun,length,offset-starts[n-1]
        yield (name,kind,addend,sec,owner,size,delta)


def baseline(k):
    import abi11
    refs=read(abi11.k.a.BASELINE)['modules']
    names=function_sets()
    abi11.k.static(k)  # Recompute provider selection, including the two specfs imports.
    for m,base in refs.items():
        path=(k/'isolated' if m in ('headless','display') else k)/m
        linked=dict(line.split() for line in (path/'resolution.tsv').read_text().splitlines() if line)
        both={s:r for s,r in linked.items() if ',' in r}
        expected={'makespecvp':'unix,specfs','specfind':'unix,specfs'} if m=='drm_core' else {}
        require(both==expected and {n:v.split(',')[-1] for n,v in linked.items()}==base['refs'],m+' provider map')
        yield m,list(sites((path/'elfdump-s.txt').read_text(),(path/'elfdump-r.txt').read_text(),names))


def audit(k,trial=None):
    names=function_sets()
    totals=Counter()
    results={}
    require(plan(k)==read(UNITS),'reconstructed flags')
    allseen=set()
    for m,refs in baseline(k):
        counts=Counter(names[row[0]] for row in refs)
        totals.update(counts)
        allseen.update(r[0] for r in refs)
        bysite=Counter(refs)
        rec=results[m]=dict(sites=counts,located=sum(bool(row[4]) for row in refs),
                        distinct=len({r[0] for r in refs}),k02_only=True)
        if trial:
            compiled=read(trial/'consumers.json')['compiled']
            subset=Counter(tuple(r) for unit,x in compiled.items() if unit.startswith(m+'/') for r in x['sites'] if r[4])
            common=subset & bysite
            rec.update(replayed=sum(subset.values()),matched=sum(common.values()),unmatched=sum((subset-bysite).values()),
                    names=sorted(set(r[0] for r in common)),k02_only=False)
    require(set(names)==allseen and totals['thunk']==5911 and totals['declaration']==4166,'import coverage')
    return dict(totals=totals,profiles=results,hardware='NOT TESTED',runtime_abi='UNVERIFIED')


if __name__=='__main__':
    folder=Path(sys.argv[1])
    if '--plan' in sys.argv:UNITS.write_text(json.dumps(plan(folder),indent=1)+'\n')
    print(json.dumps(audit(folder,Path(sys.argv[2]) if len(sys.argv)>2 and sys.argv[2]!='--plan' else None),
                     indent=2,sort_keys=True))
