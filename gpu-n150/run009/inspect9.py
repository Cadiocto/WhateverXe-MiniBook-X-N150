"""Recompute the qualification from the sealed per-step transcripts."""
import hashlib
import json
from pathlib import Path
import re
import sys
import contract as c
from contract import require,ROOT
from inspect_stack import review,load
import desktop,objects,media_review,mesa9,source9,relocate

FILE='r9-review.json'
INVALID=(ValueError,TypeError,OSError,KeyError,IndexError,AttributeError,RecursionError,
         AssertionError,StopIteration,SyntaxError)


def glx(ev,rows):
    row,text=desktop.read(ev,'server9')
    _,x=desktop.read(ev,'xorg')
    config=(ev/'xorg-dix-config.h.txt').read_text().splitlines()
    require('#define DRI2 1' in config and '#define GLX_DRI 1' not in config,'DRI2 provider')
    require(row['abi']==c.ABI,'Xorg ABI')
    for key,table in [('server',source9.ANCHORS),('client',source9.MESA)]:
        require(set(table)==set(row[key]),key)
        for src,expected in table.items():
            ref=row[key][src]
            require(set(ref['lines'])==set(expected) and all(ref['lines'].values())
                    and len(bytes.fromhex(ref['sha256']))==32,src)
    paths='\n'.join(s for v in row['config'].values() for s in v)
    root=relocate.MOVED if load(ev/'request.json')['stage'].startswith(('R10-X','R11-N')) else ROOT/'prefix'
    for k,path in [('DEFAULT_MODULE_PATH','lib/xorg/modules'),('XKB_BIN_DIRECTORY','bin'),
                   ('XKM_OUTPUT_DIR','var/xkb')]:
        require('#define '+k+' "'+str(root/path) in paths,k)
    dyn=desktop.dynamic(text)['libglx.so']
    require(dyn['soname']=='libglx.so' and 'libglxdri.la' in x and 'libglxvnd.la' in x
            and 'libglx.so' in x,'GLX link')
    symbols={}
    for cmd in row['commands']:
        if Path(cmd[0]).name!='nm':continue
        body=text.split(' $ '+repr(cmd)+'\n')[1].split('\n/var/tmp/',1)[0]
        symbols[Path(cmd[-1]).name,cmd[2]]=set(re.findall(
            r'^(?:[0-9a-f]+| +) [A-Za-z] (\w+)(?:@\S+)?$',body,re.M))
    require({'glxModuleData','__glXDRI2Provider'}<=symbols['libglx.so','--defined-only'],'GLX module')
    cross=symbols['libglx.so','--undefined-only'] & symbols['Xorg','--defined-only']
    require('LoaderSymbol' in cross,'server exports')
    require(rows['server9']['xkm'] and len(bytes.fromhex(row['xkm']))==32,'XKB')
    return dict(abi=row['abi'],glx=row['glx'],elf=dyn,xorg_provides=sorted(cross),
                xkb=row['xkm'],config=row['config'],session='NOT TESTED')


def compatibility(ev,rows):
    interlock,log=desktop.read(ev,'interlock')
    for step in ('xorg','va_x11','interlock'):
        packages={**c.PC,**c.VA} if step=='interlock' else c.PC
        c.check_pc(rows[step]['private_pc'],ROOT/'prefix',packages)
    va=desktop.read(ev,'va_x11')[1]
    require(re.findall(r'^Run-time dependency gl found: YES (\S+)',va,re.M)==['26.2.7'],'VA GL version')
    require(set(c.LIBS)<=set(desktop.dynamic(log)['joint9.so']['needed']),'joint dependencies')
    require(any('-Wl,-z,defs' in cmd and cmd[-10:-2]==[str(ROOT/'prefix/lib'/n) for n in c.LIBS]
                for cmd in interlock['commands']),'strict joint command')
    for inc in ('GL/gl.h','GL/glx.h','EGL/egl.h','gbm.h','xf86drm.h','va/va.h','va/va_drm.h',
                'va/va_x11.h','va/va_glx.h'):
        require(str(ROOT/'prefix/include'/inc) in log,'header '+inc)
    links=(ev/'r9-links.txt').read_text()
    for name in ('libGL.so','libEGL.so','libgbm.so','libdril_dri.so','libgallium-26.2.7.so',
                 'dri_gbm.so','libva-glx.so','libva-x11.so','libva-drm.so'):
        require(' -o ' in links and re.search(r' -o \S*/'+re.escape(name),links),'link '+name)
    abi=desktop.read(ev,'uapi')[1]
    ids=('80106446','c0106446')
    require(re.findall(r'^MODEL .*$',abi,re.M)==[
        'MODEL %s %s 16 %d nested-local'%(u,v,16 if u==v==ids[1] else 0)
        for u in ids for v in ids],'nested GETPARAM')
    require(interlock['control']['rc']==0 and interlock['relro']['rc']!=0 and
            interlock['relro']['text'].strip() in log and interlock['relro']['text'].strip(),
            'isolated RELRO classification')
    require('+    return drmIoctl(fd, request, arg);' in (ev/'r9-provider.diff').read_text(),
            'SunOS wrapper')
    return dict(pkg=interlock['private_pc'],relro=interlock['relro'],
                links=hashlib.sha256(links.encode()).hexdigest(),local_pairs=4,
                payload_rejections=24,device='NOT TESTED')


def audit(ev,*,session=False):
    request=load(ev/'request.json')
    if session:
        require((request['stage'] in ('R10-X01','R10-X02','R10-X03') and request['scope']=='SESSION') or
                (request['stage'] in ('R11-N01','R11-N02') and request['scope']=='PROFILES'),'X profile')
    else:
        require(request['stage'] in ('R9-U01','R9-U02','R9-U03','R9-U04','R9-U05') and request['scope']=='UNIFIED','profile')
    summary=review(ev,steps=c.STEPS)
    if summary['failed']:
        return summary
    rows=load(ev/'r8-trials.json')
    c.check_plan('UNIFIED' if session else request['scope'],rows)
    require(not summary['unavailable'],'unpinned inputs')
    summary['mesa']=desktop.audit(ev,session)
    summary['warnings']=mesa9.diagnostics(desktop.read(ev,'mesa')[1])
    summary['desktop']=desktop.joint(ev,session)
    summary['prefix']=desktop.path_audit(ev)
    summary['gmm']=objects.audit(ev)
    summary['media']=media_review.audit(ev)
    summary['glx']=glx(ev,rows)
    summary['compatibility']=compatibility(ev,rows)
    row,text=desktop.read(ev,'relocate')
    data=load(ev/'r9-runtime.json')
    require(relocate.sha(ev/'r9-runtime.json')==row['runtime_sha256'],'runtime hash')
    for entry in data['files'].values():
        require(all(v.strip() and v.strip() in text for v in
                    (entry['elf'],entry['dynamic'],entry['ldd']['text'])),'runtime record')
    require(all(v['text'].strip() in text for v in data['startup'].values()),'loader log')
    summary['relocated']=relocate.validate(data,rows)
    if request['stage']!='R9-U01':
        relocate.editor_trace(row['commands'])
        installed=rows['interlock']['installed']
        require(set(installed)==set(c.LIBS)|{'libigdgmm.so.12'} and
                'Installed stack '+json.dumps(installed,sort_keys=True) in desktop.read(ev,'interlock')[1],
                'installed inventory')
        for n,value in installed.items():
            require(data['files']['lib/'+n]['original']==value,'installed identity '+n)
        final_va=desktop.dynamic(desktop.read(ev,'interlock')[1])
        for n in ('libva.so.2','libva-drm.so.2'):
            expected=rows['libva']['objects'][n]['needed']
            require(final_va[n]['soname']==n and set(expected)<=set(final_va[n]['needed'])
                    and final_va[n]['needed']==summary['relocated']['files']['lib/'+n]['needed'],
                    'final VA '+n)
        summary['installed']=installed
        import module9
        symbols=rows['server9']['elf_abi']
        require('ELF module versions '+json.dumps(symbols,sort_keys=True) in desktop.read(ev,'server9')[1],
                'module version trace')
        summary['elf_abi']=module9.check(symbols,{**rows['xorg']['elf'],'libglx.so':rows['server9']['glx']})
        require(rows['media']['capabilities']==load(c.GPU/'evidence/run009/cap-fixed.json'),
                'native capability check')
        change=(ev/'r9-capabilities.diff').read_text()
        require('pci_device != 0x46d4' in change and change.count('+    tmp = 0;')==15,
                'GETPARAM + PAT evidence')
        require(relocate.sha(ev/'r9-identity.json')==rows['inventory']['identity9'],'IPS proof')
        summary['guest_files']=load(ev/'r9-identity.json')['guest_files']
        summary['caps']=rows['media']['capabilities']
        expected=(c.GPU/'evidence/run009/lfp-checked.log').read_text().splitlines()[-1]
        require(rows['uapi']['lfp']==expected and expected in desktop.read(ev,'uapi')[1],
                'guest LFP model')
        summary['lfp']=expected
        for k in ('drmIoctl','drmGetDevice2','drmFreeDevice'):
            require(any(k in s and 'R_AMD64_' in s for s in data['relocations']),'iHD relocation '+k)
        summary['drm_relocations']=data['relocations']
        summary['bindings']=data['bindings']
    if (request['stage'].startswith(('R10-X','R11-N')) or request['stage']>='R9-U04'):
        import fini9,resolve9,glx9
        require(data['gl_symbols']['text'].strip() in text and
                all(s in text for s in data['bindings']),'GLX and iHD loader evidence')
        summary['lookup']=resolve9.check(data)
        summary['glx_partition']=glx9.verify(ev)
        summary['finalizer']=fini9.verify(ev,*desktop.read(ev,'mesa'))
    if (request['stage'].startswith(('R10-X','R11-N')) or request['stage']>='R9-U05'):
        import xkm_writer9
        summary['xkm_proof']=xkm_writer9.verify(ev,rows,data,ROOT)
    summary.update(library_loading='PASS VM ONLY',runtime='DEVICE NOT TESTED')
    return summary


def validated(ev,out):
    try:
        summary=audit(ev)
        return (summary['failed']==[] and load(ev/FILE)==summary==load(out/FILE)
                and (ev/FILE).read_bytes()==(out/FILE).read_bytes())
    except INVALID:
        return False


if __name__=='__main__':
    ev,out=Path('evidence'),Path('outputs')
    try:
        result=audit(ev)
    except INVALID as exc:
        result=dict(failed=['audit'],error=type(exc).__name__+' '+str(exc),kernel='NOT REBUILT')
    (ev/FILE).write_text(json.dumps(result,indent=2)+'\n')
    print(result.get('error',result['failed']))
    if result['failed']:
        sys.exit(1)
    out.mkdir(exist_ok=True)
    (out/FILE).write_bytes((ev/FILE).read_bytes())
