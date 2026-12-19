"""Static C probes for the pinned K02 SDK and real sources in the VM."""
from pathlib import Path
import sys,os,subprocess as sp,shutil,re,json,traceback
import consumer12 as c
from consumer12 import HERE,GPU,read,sha,require,UNITS,CC
BASE=Path(c.BASE)
sys.path[:0]=[str(GPU/k) for k in ('run005','ci')]
D=BASE/'drm'
SDK=BASE/'sdk'
TREE='5b76c9ffaa7515e765dc6e778c56b5c35d144f21'
P=read(GPU/'ci/pins.json')


def collect(root,ev):
    import prepare
    require(root.name=='components','folder')
    root.parent.mkdir(parents=True,exist_ok=True)
    drm=root.parent/'drm'
    prepare.checkout('https://github.com/isoriano1968/illumos-drm.git',drm,P['drm'],TREE)
    require((drm/'.git').is_dir() and not (drm/'.git').is_symlink(),'private checkout')
    shutil.rmtree(drm/'.git')
    for name,digest in [('drm.h','f175c47093d0d35ed7503c8d9fdd18ca50d30adbed5b6b7385f4138a0872fb7b'),
                        ('drm_mode.h','ba4406e21cd3071abc61a17caa8d35705ebffdaa32743d57ee4ece658e8f2f1d')]:
        prepare.get(prepare.RAW+'OpenIndiana/gfx-drm/'+P['headers']+'/usr/src/uts/common/drm/'+name,
                    root.parent/'headers'/name,digest)
    (ev/'checkout12.json').write_text(json.dumps(dict(commit=P['drm'],tree=TREE,
        plan=sha(UNITS),flags=sha(drm/'usr/src/uts/common/io/linuxkpi/kflags.sh')),indent=2)+'\n')


def command(row,flags):
    m,index,src,obj,dep=row
    for v in (src,obj):require(v.startswith(('drm/','isolated/')) and '..' not in Path(v).parts,'relative')
    obj=BASE/obj
    args=[t.replace('@UNIT@',Path(src).stem) for t in flags[index]]
    require('-nostdinc' in args and '-m64' in args and '-D_KERNEL' in args,'wrong flags')
    orig=[CC,*args,*(['-MD','-MF',str(obj.with_suffix('.d'))] if dep else []),'-c',str(BASE/src),'-o',str(obj)]
    return orig


def declarations(raw,watch):
    # GCC's declaration dump is taken from the preprocessed unit, not a grep of /usr/include.
    items={}
    for line in raw.splitlines():
        if '*/' not in line:continue
        matched=re.match(r'.*?\*/\s+.*?\b([A-Za-z_]\w*)\s*\(',line)
        if matched and matched[1] in watch:
            name=matched[1]
            items.setdefault(name,[]).append(' '.join(line.split()))
    return items


def guest(ev):
    import isolate
    import providers12
    require(sys.platform.startswith('sunos') and os.uname().version=='illumos-b566148705' and
            Path.cwd()==BASE and os.getuid()==0,'wrong VM')
    query=read(ev/'checkout12.json')
    require(query['plan']==sha(UNITS) and query['flags']==sha(D/'usr/src/uts/common/io/linuxkpi/kflags.sh'),'inputs')
    p=read(UNITS)
    info={'compiled':{},'failed':{},'headers':{},'macros':{},'gcc':sp.check_output([CC,'--version'],text=True).splitlines()[0]}
    require('14.3.0' in info['gcc'],'K02 gcc')
    shutil.copytree('/usr/include',SDK,symlinks=True)
    if not (SDK/'drm/drm.h').exists():
        (SDK/'drm').mkdir(exist_ok=True)
        for f in (BASE/'headers').glob('*.h'):shutil.copyfile(f,SDK/'drm'/f.name)
    (BASE/'isolated').mkdir()
    isolate.prepare(D,BASE/'isolated/copy')
    for key in c.PROFILES:
        sysinc=D/'usr/src/uts/intel'/key/'sysinc'
        sysinc.mkdir(parents=True)
        for part in 'sys vm asm ia32 amd64 netinet inet net rpc'.split():
            if (SDK/part).exists():(sysinc/part).symlink_to(SDK/part)
    # Match the two vendored headers and two translation units staged by
    # drm_helpers/Makefile. Nothing leaves the temporary tree.
    for rel in ('include/drm/drm_mm.h','include/drm/drm_cache.h',
                'drivers/gpu/drm/drm_mm.c','drivers/gpu/drm/drm_cache.c'):
        dest=D/'usr/src/uts/intel/drm_helpers/obj64/src/linux'/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(D/'usr/src/contrib/linux'/rel,dest)
    names=c.function_sets()
    out=ev/'consumer12'
    out.mkdir()
    def save(): (ev/'consumers.json').write_text(json.dumps(info,indent=1,sort_keys=True)+'\n')
    for row in p['units']:
        mod,idx,src,obj,dep=row
        src,obj=BASE/src,BASE/obj
        key=mod+'/'+src.stem
        dest=out/key
        dest.parent.mkdir(exist_ok=True)
        obj.parent.mkdir(exist_ok=True,parents=True)
        aux=obj.with_suffix('.aux')
        depfile=obj.with_suffix('.d')
        orig=command(row,p['flags'])
        extra=['-aux-info',str(aux)]
        if not dep:extra+=['-MD','-MF',str(depfile)]
        cmd=orig[:1]+extra+orig[1:]
        try:
            with dest.with_suffix('.log').open('wb') as log:
                log.write((json.dumps(cmd)+'\n').encode())
                sp.run(cmd,stdout=log,stderr=sp.STDOUT,check=True,timeout=120)
            r=dict(source=sha(src),object=sha(obj))
            if src.name=='i915_illumos.c':r['candidate_match']=r['object']==p['candidates'][mod]
            raw=depfile.read_text().replace('\\\n',' ').split(':',1)[1]
            r['headers']=[]
            for n in raw.split():
                f=Path(n)
                if f==src:continue
                require(f.is_absolute() and BASE in f.parents,'outside private SDK '+n)
                name=str(f.relative_to(BASE))
                r['headers'].append(name)
                if name not in info['headers']:info['headers'][name]=sha(f)
            if str(idx) not in info['macros']:
                idxargs=orig[1:orig.index('-MD') if dep else orig.index('-c')]
                raw=sp.check_output([CC,*idxargs,'-E','-dM',str(src)],stderr=sp.DEVNULL,text=True,timeout=60)
                table=dict(line.split(' ',2)[1:] for line in raw.splitlines() if line.count(' ')>=2 and line.startswith('#define '))
                info['macros'][str(idx)]={k:table.get(k) for k in ('_LP64','__amd64','__SIZEOF_POINTER__',
                   '__SIZEOF_LONG__','__BYTE_ORDER__','_KERNEL','__KERNEL__','I915N_DISPLAY','DEBUG','_DEBUG',
                   'NDEBUG','CONFIG_DRM_I915','CONFIG_DRM_I915_DEBUG','_DDI_STRICT')}
                dest.with_suffix('.macros').write_text(raw)
            entries=declarations(aux.read_text(errors='replace'),names)
            r['decls']=entries
            dest.with_suffix('.decl').write_text(''.join(line+'\n' for k in sorted(entries) for line in entries[k]))
            shutil.copyfile(depfile,dest.with_suffix('.deps'))
            logs=[]
            for opt in ('s','r'):
                data=sp.check_output(['elfdump','-'+opt,str(obj)],text=True,errors='replace',timeout=30)
                dest.with_suffix('.'+opt).write_text(data)
                logs.append(data)
            r['sites']=list(c.sites(*logs,names))
            r['undefined']=sorted({s.split()[-1] for s in logs[0].splitlines()
                                    if ' UNDEF ' in s and s.split()[-1] in names})
            info['compiled'][key]=r
        except Exception as exc:
            with dest.with_suffix('.log').open('a') as log:traceback.print_exc(file=log)
            info['failed'][key]=str(exc)
        obj.unlink(missing_ok=True)
        aux.unlink(missing_ok=True)
    save()
    print('K02 C consumers',len(info['compiled']),'failed',len(info['failed']),flush=True)
    import portable12
    portable12.guest(ev,D,p)
    providers12.record(ev)


def validate(ev):
    import portable12
    s=read(ev/'checkout12.json')
    require(s['plan']==sha(UNITS) and s['commit']==P['drm'] and s['tree']==TREE,'consumer source')
    p=read(UNITS)
    probe=read(ev/'consumers.json')
    expect={m+'/'+Path(src).stem for m,idx,src,obj,dep in p['units']}
    require(len(expect)==len(p['units']) and set(probe['compiled']).isdisjoint(probe['failed']) and
            set(probe['compiled'])|set(probe['failed'])==expect,'missing consumer')
    require((ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes()!=b'','packages')
    names=c.function_sets()
    for key,r in probe['compiled'].items():
        root=ev/'consumer12'/key
        require(r['sites']==list(map(list,c.sites(root.with_suffix('.s').read_text(),
                 root.with_suffix('.r').read_text(),names))),'consumer relocations')
    return dict(compiled=len(probe['compiled']),failed=sorted(probe['failed']),
        declarations=len(set().union(*(set(x['decls']) for x in probe['compiled'].values()))),
        runtime='UNVERIFIED',hardware='NOT TESTED',portable=portable12.validate(ev))


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='collect':collect(*map(Path,sys.argv[2:]))
    elif mode=='guest':guest(Path(sys.argv[2]))
    elif mode=='inspect':
        summary=validate(Path('evidence'))
        Path('outputs').mkdir(exist_ok=True)
        Path('outputs/inventory.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(summary)
    else:raise ValueError(mode)
