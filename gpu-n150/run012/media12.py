"""Read two immutable N02 archives. No dlopen of foreign binaries on the host."""
import ast,hashlib,json,os,shlex,subprocess,sys,tarfile,tempfile,zipfile
from pathlib import Path


def check(ok,why):
    if not ok:raise ValueError(why)


GPU=Path(__file__).resolve().parents[1]
IHD='dri/iHD_drv_video.so'
STAGE='/var/tmp/oi-gpu.native/components/target11'


def loader(j,order,manifest):
    # RUN009 load9.c logs both the dlopen target and the dladdr provider.
    # A name alone conflates iHD's drmIoctl with libdrm's own lookup.
    source=ast.parse((GPU/'run009/contract.py').read_bytes())
    api=next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign)
             and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='API')
    names=list(api) if order=='clients' else [IHD]+[n for n in api if n!=IHD]
    check(j['moved']==STAGE and j['build_hidden'] is True,'N02 staging')
    log=j['load'][order]
    check(type(log['rc']) is int and log['rc']==0,'N02 native load')
    root=STAGE+'/lib/'
    rows=[]
    for name in names:
        rows.append(['OPEN',root+name])
        for symbol in api[name]:
            provider='libdrm.so.2' if name==IHD and symbol in ('drmIoctl','drmGetDevice2') else name
            rows.append(['SYMBOL',root+name,symbol,root+provider])
    rows.extend(['CLOSE',root+name] for name in reversed(names))
    observed=[]
    for line in log['text'].splitlines():
        fields=line.split('\t')
        if fields[0] not in ('OPEN','SYMBOL','CLOSE'):continue
        if fields[0]=='SYMBOL':
            check(len(fields)==4,'loader symbol fields')
            fields[3]=os.path.normpath(fields[3])
        observed.append(fields)
    check(observed==rows,'loader target, provider or lifetime')
    out={}
    for row in observed:
        if row[0]!='SYMBOL':continue
        _,target,symbol,path=row
        if symbol in ('__vaDriverInit_1_22','mosdrmIoctl','drmIoctl') and target==root+IHD or (
            symbol=='InitializeGmm' or order=='clients' and symbol in
            ('vaInitialize','vaGetDisplayDRM','vaGetDisplayGLX','vaGetDisplay')):
            rel=path[len(STAGE)+1:]
            digest=j['files'][rel]['sha256']
            check(manifest[rel]['sha256']==digest,'N02 provider digest '+rel)
            out[symbol]=[rel,digest]
    check(len(out)==(8 if order=='clients' else 4),'N02 media API')
    return out


def verify(evidence,driver):
    j=json.loads(evidence.read('native11.json'))
    link=evidence.read('media-link.txt').decode()
    adln=json.loads(evidence.read('media-adln.json'))
    check(any('-DIGFX_GEN12_ADLN_SUPPORTED' in x['command'] for x in adln)
          and 'media_interfaces_g12_adln.cpp.o' in link,'ADL-N build')
    args=shlex.split(link)
    check(len(link.splitlines())==1 and args.count('-o')==1 and
          args[args.index('-o')+1]=='media_driver/iHD_drv_video.so','iHD link output')
    objects=[Path(s).name for s in args if s.endswith('.o')]
    check(objects.count('media_interfaces_g12_adln.cpp.o')==1,'ADL-N object')
    manifest=json.loads((GPU/'evidence/run011/N02-native.json').read_bytes())['files']
    i=j['files']['lib/dri/iHD_drv_video.so']
    pin=manifest['lib/dri/iHD_drv_video.so']
    check(driver.is_file() and not driver.is_symlink() and driver.stat().st_size==pin['bytes']
          and i['sha256']==pin['sha256'],'N02 binary identity')
    with driver.open('rb') as f:
        check(hashlib.file_digest(f,'sha256').hexdigest()==i['sha256'],'iHD binary')
    for lib in ('libigdgmm.so.12','libdrm.so.2'):
        check(i['dynamic']['resolution'][lib]==j['moved']+'/lib/'+lib,'private imports')
    imports={key:loader(j,key,manifest) for key in ('clients','driver')}
    def nm(*args):
        return {s[2]:s[0] for s in (line.split(maxsplit=2) for line in subprocess.check_output(
            ['nm','--defined-only','-C',*args,driver],text=True).splitlines()) if len(s)==3 and s[1] in ('t','T')}
    public=nm('-D')['__vaDriverInit_1_22']
    symbols=nm()
    paths={}
    for label,codec,arch in [('H.264','Avc','M12'),('HEVC','Hevc','M12'),('VP9','Vp9','G12'),('AV1','Av1','G12')]:
        unit='decode_'+codec.lower()+'_pipeline_'+('m12' if codec=='Vp9' else arch.lower())+'.cpp.o'
        check(objects.count(unit)==1,'link '+unit)
        prefix='decode::'+codec+'Pipeline'+arch+'::'
        paths[label]=dict(link_unit=unit,functions={prefix+k:symbols[prefix+k] for k in ('Initialize(void*)','Execute()')})
    return dict(load=imports,va_1_22=public,decode=paths,hardware='NOT TESTED',profiles='UNQUERIED')


if __name__=='__main__':
    root=Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(root/'evidence/R11-N02-17327089589.zip') as e:
        driver=Path(d)/'n02.so'
        if len(sys.argv)>2:driver=Path(sys.argv[2])
        else:
            import shutil
            with zipfile.ZipFile(root/'chuwi/R11-N02-17328195734.zip') as z,z.open('chuwi11.tar.xz') as raw, \
                    tarfile.open(fileobj=raw,mode='r|xz') as t:
                for f in t:
                    if f.name=='lib/dri/iHD_drv_video.so':
                        check(f.isfile() and f.size==472665600,'iHD size')
                        with driver.open('wb') as out:shutil.copyfileobj(t.extractfile(f),out)
                        break
        print(json.dumps(verify(e,driver),sort_keys=True,indent=2))
