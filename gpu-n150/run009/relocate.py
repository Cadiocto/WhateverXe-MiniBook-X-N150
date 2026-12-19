"""Stage regular ELF copies. Hide the build prefix, clear LD_* and measure two orders."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess as sp
import contract as c
from contract import require,ROOT,HERE
MOVED=ROOT/'relocated9'
PRIVATE={Path(name).name:name for name in c.RUNTIME if name.startswith('lib/')}
ORDERS={'clients':list(c.API)+['joint9.so'],
        'driver':['dri/iHD_drv_video.so']+[n for n in c.API if n!='dri/iHD_drv_video.so']+['joint9.so']}


def runpath(name):
    rel=os.path.relpath('lib',Path(name).parent)
    return '$ORIGIN'+('' if rel=='.' else '/'+rel)+':/usr/gcc/14/lib/amd64:/usr/clang/21/lib'


def edit_command(name):
    require(name in c.RUNTIME,'non-private object')
    # The inherited PATH has /usr/gnu/bin before /usr/bin. GNU binutils
    # elfedit edits ELF headers only and cannot issue a dyn:runpath command.
    return ['/usr/bin/elfedit','-e','dyn:runpath '+runpath(name),str(ROOT/'pack9'/name)]


def editor_trace(commands):
    actual=[cmd for cmd in commands if cmd and Path(cmd[0]).name=='elfedit']
    require(actual==[edit_command(n) for n in c.RUNTIME],'native editor sequence')


def inputs(b):
    root=b.base/'xorg-server-21.1.25/hw/xfree86'
    return {**{k:root/v for k,v in c.MODULES.items()},'lib/joint9.so':b.base/'joint9.so',
            'lib/dri/iHD_drv_video.so':next((b.base/'media-build').rglob('iHD_drv_video.so'))}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def measure(b):
    require(b.base==ROOT and b.prefix==ROOT/'prefix','private roots')
    pack=b.base/'pack9'
    pack.mkdir(mode=0o700)
    files=inputs(b)
    evidence=b.evidence/'r9-runtime.json'
    data={'files':{},'startup':{}}
    def store():
        evidence.write_text(json.dumps(data,indent=2)+'\n')
        b.record['runtime_sha256']=sha(evidence)
    try:
        for name in c.RUNTIME:
            src=files.get(name,b.prefix/name)
            dst=pack/name
            dst.parent.mkdir(exist_ok=True,parents=True)
            require(src.resolve().is_relative_to(ROOT),'source '+name)
            shutil.copyfile(src,dst)
            dst.chmod(0o700 if name.startswith('bin/') else 0o600)
            row=data['files'][name]=dict(original=sha(dst))
            b.run(b.base,*edit_command(name))
            row['sha256']=sha(dst)
        editor_trace(b.record['commands'])
        pack.rename(MOVED)
        hidden=b.base/'offline9'
        b.prefix.rename(hidden)
        try:
            require(not os.path.lexists(b.prefix) and not pack.exists(),'old prefix still visible')
            b.env=dict(PATH='/usr/bin:/usr/sbin',LC_ALL='C',HOME=str(b.base),
                       GBM_BACKENDS_PATH=str(MOVED/'lib/gbm'),LIBGL_DRIVERS_PATH=str(MOVED/'lib/dri'),LIBVA_DRIVERS_PATH=str(MOVED/'lib/dri'))
            data.update(env=b.env,absent=[str(pack),str(b.prefix)])
            for name,row in data['files'].items():
                target=MOVED/name
                row['elf']=b.capture('elfdump','-e',target)
                row['dynamic']=b.capture('elfdump','-d',target)
                row['ldd']=b.capture('ldd',target,allow=True)
            for k,order in ORDERS.items():
                values=[v for n in order for v in (MOVED/'lib'/n,','.join(c.API.get(n,[])))]
                data['startup'][k]=b.capture(b.base/'loader9',*values,allow=True)
            if b.stage!='R9-U01':
                # Record only the three relevant relocation names. Diagnostic
                # binding output is additional evidence, not the loader oracle.
                driver=MOVED/'lib/dri/iHD_drv_video.so'
                def matches(lines):
                    return [s for s in lines if re.search(r'\bdrm(?:Ioctl|GetDevice2|FreeDevice)\b',s)]
                with sp.Popen(['elfdump','-r',driver],env=b.env,cwd=b.base,stdout=sp.PIPE,
                              text=True,errors='replace') as proc:
                    data['relocations']=matches(proc.stdout)
                    require(proc.wait()==0,'driver relocations')
                args=[v for n in ORDERS['driver'] for v in (MOVED/'lib'/n,','.join(c.API.get(n,[])))]
                binding=sp.run([b.base/'loader9',*args],cwd=b.base,
                               env=dict(b.env,LD_DEBUG='bindings'),stdout=sp.PIPE,
                               stderr=sp.PIPE,text=True,errors='replace',timeout=150)
                data['bindings']=matches(binding.stderr.splitlines())
                print('resolver evidence',binding.returncode,data['relocations'],data['bindings'],file=b.log)
                if (b.stage.startswith(('R10-X','R11-N')) or b.stage>='R9-U04'):
                    import resolve9
                    data['binding_rc']=binding.returncode
                    data['gl_symbols']=b.capture(b.base/'loader9',MOVED/'lib/libGL.so.1',
                                                  ','.join(resolve9.clients()),allow=True)
                require(binding.returncode==0,'binding replay')
            out=b.base/'moved9.xkm'
            b.run(b.base,MOVED/'bin/xkbcomp','-w','0','-xkm',HERE/'map9.xkb',out)
            data['xkm']=sha(out)
            if (b.stage.startswith(('R10-X','R11-N')) or b.stage>='R9-U05'):
                import xkm_writer9
                b.record['xkm']=data['xkm']
                b.record['xkm_series']=xkm_writer9.measure(b,'relocate')
            require(not os.path.lexists(b.prefix),'prefix recreated')
        finally:
            hidden.rename(b.prefix)
    finally:
        store()
    validate(data,b.rows)
    if (b.stage.startswith(('R10-X','R11-N')) or b.stage>='R9-U04'):
        resolve9.check(data)


def library_result(order,result):
    require(result['rc']==0,'dlopen/dlsym/dlclose failure')
    opened=[]
    symbols={}
    for line in result['text'].splitlines():
        if line.startswith('OPEN\t'):
            opened.append(line.split('\t')[1])
        if line.startswith('SYMBOL\t'):
            _,target,func,source=line.split('\t')
            require((target,func) not in symbols,'duplicate symbol')
            symbols[target,func]=os.path.normpath(source)
    lib=MOVED/'lib'
    require(opened==[str(lib/n) for n in order],'incomplete load order')
    expected={}
    for name in order:
        for symbol in c.API.get(name,[]):
            provider='libdrm.so.2' if name.endswith('iHD_drv_video.so') and symbol in (
                'drmIoctl','drmGetDevice2') else name
            expected[str(lib/name),symbol]=str(lib/provider)
    require(expected==symbols,'provider mismatch')
    return len(symbols)


def elf_record(name,row):
    for k in ('original','sha256'):
        require(re.fullmatch('[a-f0-9]{64}',row[k]),k)
    require(all(v in row['elf'] for v in ('ELFCLASS64','ELFDATA2LSB','EM_AMD64')),name+' machine')
    dyn=row['dynamic']
    def tags(t):
        return re.findall(r'\]\s+'+t+r'\s+\S+\s+(\S+)',dyn)
    paths=tags('RUNPATH')
    require(paths==[runpath(name)] and tags('RPATH') in [[],paths],name+' path')
    needed=tags('NEEDED')
    require(needed and not any('/' in n for n in needed) and 'TEXTREL' not in dyn,name+' dependencies')
    soname=tags('SONAME')
    if name.startswith('lib/') and name!='lib/joint9.so':
        label='libdril_dri.so' if name.endswith('iris_dri.so') else Path(name).name
        require(soname==[label],name+' soname')
    ldd=row['ldd']['text']
    require(row['ldd']['rc']==0 and 'not found' not in ldd.lower() and
            not any(str(ROOT/v) in ldd for v in ('prefix','pack9','offline9')),name+' ldd')
    found={}
    for key,p in re.findall(r'^\s*(\S+)\s+=>\s+(\S+)',ldd,re.M):
        actual=os.path.normpath(p)
        if key in PRIVATE:
            require(actual==str(MOVED/PRIVATE[key]),name+' wrong '+key)
        else:
            require(actual.startswith(('/usr/','/lib/')),name+' non-system '+key)
        found[key]=actual
    require(set(needed)<=set(found),name+' missing dependencies')
    return dict(soname=soname,needed=needed,runpath=paths,sha256=row['sha256'])


def validate(data,rows):
    require(data['absent']==[str(ROOT/'pack9'),str(ROOT/'prefix')] and
            data['env']==dict(PATH='/usr/bin:/usr/sbin',LC_ALL='C',HOME=str(ROOT),
                GBM_BACKENDS_PATH=str(MOVED/'lib/gbm'),LIBGL_DRIVERS_PATH=str(MOVED/'lib/dri'),LIBVA_DRIVERS_PATH=str(MOVED/'lib/dri')),
            'not isolated')
    require(set(data['files'])==set(c.RUNTIME) and set(ORDERS)==set(data['startup']),'runtime set')
    original={**rows['xorg']['elf'],**rows['mesa']['elf'],'libglx.so':rows['server9']['glx'],
              'libgallium-26.2.7.so':rows['desktop']['gallium'],'iHD_drv_video.so':rows['media']['iHD']}
    for name,digest in original.items():
        require(data['files'][PRIVATE.get(name,'bin/'+name)]['original']==digest,name+' identity')
    files={k:elf_record(k,r) for k,r in data['files'].items()}
    require(set(c.LIBS)<=set(files['lib/joint9.so']['needed']),'joint link')
    require('libGL.so.1' in files['lib/libva-glx.so.2']['needed'],'VA GL')
    require(data['xkm']==rows['server9']['xkm'],'moved XKB')
    counts={k:library_result(seq,data['startup'][k]) for k,seq in ORDERS.items()}
    return dict(files=files,symbols=counts,xkm=data['xkm'],drmIoctl=str(MOVED/'lib/libdrm.so.2'))
