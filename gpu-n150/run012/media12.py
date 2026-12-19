"""Read two immutable N02 archives. No dlopen of foreign binaries on the host."""
import hashlib,json,subprocess,sys,tarfile,tempfile,zipfile
from pathlib import Path


def check(ok,why):
    if not ok:raise ValueError(why)


def verify(evidence,driver):
    j=json.loads(evidence.read('native11.json'))
    link=evidence.read('media-link.txt').decode()
    adln=json.loads(evidence.read('media-adln.json'))
    check(any('-DIGFX_GEN12_ADLN_SUPPORTED' in x['command'] for x in adln)
          and 'media_interfaces_g12_adln.cpp.o' in link,'ADL-N build')
    i=j['files']['lib/dri/iHD_drv_video.so']
    with driver.open('rb') as f:
        check(hashlib.file_digest(f,'sha256').hexdigest()==i['sha256'],'iHD binary')
    for lib in ('libigdgmm.so.12','libdrm.so.2'):
        check(i['dynamic']['resolution'][lib]==j['moved']+'/lib/'+lib,'private imports')
    imports={}
    for name in ('clients','driver'):
        r=j['load'][name]
        check(r['rc']==0,'N02 native load')
        syms={x[2]:x[3] for x in (line.split('\t') for line in r['text'].splitlines()) if x[0]=='SYMBOL'}
        imports[name]={}
        for sym in (['__vaDriverInit_1_22','mosdrmIoctl','drmIoctl','InitializeGmm']+
                    (['vaInitialize','vaGetDisplayDRM','vaGetDisplayGLX','vaGetDisplay'] if name=='clients' else [])):
            v=syms[sym]
            check(v.startswith(j['moved']+'/lib/'),'unexpected provider')
            rel=v[len(j['moved'])+1:]
            imports[name][sym]=[rel,j['files'][rel]['sha256']]
    def nm(*args):
        return {s[2]:s[0] for s in (line.split(maxsplit=2) for line in subprocess.check_output(
            ['nm','--defined-only','-C',*args,driver],text=True).splitlines()) if len(s)==3 and s[1] in ('t','T')}
    public=nm('-D')['__vaDriverInit_1_22']
    symbols=nm()
    paths={}
    for label,codec,arch in [('H.264','Avc','M12'),('HEVC','Hevc','M12'),('VP9','Vp9','G12'),('AV1','Av1','G12')]:
        unit='decode_'+codec.lower()+'_pipeline_'+('m12' if codec=='Vp9' else arch.lower())+'.cpp.o'
        check(unit in link,'link '+unit)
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
