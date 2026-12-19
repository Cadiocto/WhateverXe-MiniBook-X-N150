"""Static desktop qualification using recorded Meson, Ninja, ELF and Xorg evidence."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys


def require(cond,why):
    if not cond:
        raise ValueError(why)


def read(ev,key):
    row=json.loads((ev/'r8-trials.json').read_text())[key]
    raw=(ev/('r8-'+key+'.log')).read_bytes()
    require(row['log_sha256']==hashlib.sha256(raw).hexdigest(),key+' log hash')
    return row,raw.decode(errors='replace')


def dynamic(log):
    elf={}
    current=None
    for line in log.splitlines():
        if ' $ [' in line:
            cmd=ast.literal_eval(line.split(' $ ',1)[1])
            current=None
            if cmd[:2]==['elfdump','-d']:
                current=Path(cmd[2]).name
                require(current not in elf,'duplicate ELF')
                elf[current]={'needed':[]}
        elif current and re.match(r'^\s*\[\d+\]\s+(NEEDED|SONAME)\s+',line):
            kind=line.split()[1]
            if kind=='NEEDED':
                elf[current]['needed'].append(line.split()[-1])
            else:
                require('soname' not in elf[current],'duplicate SONAME')
                elf[current]['soname']=line.split()[-1]
    return elf


def mesa(row,log,dual=False):
    entries=re.findall(r'^\[(\d+)/(\d+)\]',log,re.M)
    total=len(entries) if dual else 1580
    indices=[int(i) for i,n in entries if int(n)==total]
    require((total>1580 if dual else total==1580) and len(entries)==total
            and indices==list(range(1,total+1)) and row['status']=='PASS' and row['rc']==0,'Ninja ledger')
    if dual:
        require('swrast_dri.so' in log and 'libsoftpipe.a' in log and
                any('-Dgallium-drivers=iris,softpipe' in cmd for cmd in row['commands']),'software companion')
    for section,key,value in [('Gallium','Drivers','iris'),('OpenGL','OpenGL','YES'),
             ('GLX','Provider','dri'),('EGL','Enabled','YES'),('GBM','Enabled','YES'),
             ('Vulkan','Drivers','NO'),('Video','APIs','NO'),('LLVM','Version','21.1.8')]:
        chunk=log.split('\n  '+section+'\n',1)[1].split('\n\n',1)[0]
        if dual and section=='Gallium':
            require(re.search(r'^ +Drivers +: iris(?:,? +| *\n +)softpipe *$',chunk,re.M),section)
            continue
        require(re.search(r'^ +'+key+r' +: '+re.escape(value)+r' *$',chunk,re.M),section)
    for marker in ('libiris_per_hw_ver120.a','libiris.a','libgallium-26.2.7.so','iris_dri.so',
                   'libdril_dri.so','libgbm.so.1','libEGL.so.1','libGL.so.1'):
        require(marker in log,marker)
    require('Installing symlink pointing to libdril_dri.so to ' in log,'DRI installation')
    elf=dynamic(log)
    common={'libgallium-26.2.7.so','libdrm.so.2','libxcb-dri3.so.0','libxcb-present.so.0'}
    expect={'iris_dri.so':{'libgbm.so.1','libLLVM.so.21.1'},
            'libGL.so.1':common|{'libxcb-glx.so.0'},'libEGL.so.1':common|{'libgbm.so.1'},
            'libgbm.so.1':{'libdrm.so.2'}}
    require(set(elf)==set(row['elf'])==set(expect),'Mesa ELF set')
    for n,deps in expect.items():
        require(elf[n]['soname']==('libdril_dri.so' if n=='iris_dri.so' else n)
                and deps<=set(elf[n]['needed']) and len(bytes.fromhex(row['elf'][n]))==32,n)
        elf[n]['sha256']=row['elf'][n]
    return dict(ninja=len(indices),elf=elf,drivers=(['iris','softpipe'] if dual else ['iris']),runtime='NOT TESTED',
                warnings=dict(Counter(re.findall(r'warning: [^\n]*\[(-W[^\]]+)\]',log))))


def audit(ev,dual=False):
    row,log=read(ev,'mesa')
    result=mesa(row,log,dual)
    end='[{0}/{0}]'.format(result['ninja'])
    controls=[('incomplete',log.replace(end,'')),
              ('software',log.replace('Drivers         : iris','Drivers         : softpipe')),
              ('missing DRI3',log.replace('libxcb-dri3.so.0','missing')),
              ('wrong loader',log.replace('libdril_dri.so','other.so'))]
    result['rejected']=[]
    for reason,bad in controls:
        try:
            mesa(row,bad,dual)
        except ValueError:
            result['rejected'].append(reason)
        else:
            raise ValueError('bad record accepted '+reason)
    return result


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))


def server(ev):
    row,log=read(ev,'xorg')
    config=(ev/'xorg-dix-config.h.txt').read_text()
    flags=('COMPOSITE','DRI3','PRESENT','GLXEXT','GLAMOR','GLAMOR_HAS_GBM','XTRANS_SEND_FDS')
    require(all('#define '+n+' 1' in config.splitlines() for n in flags),'Xorg configuration')
    drivers,=re.findall(r'^#define DRI_DRIVER_PATH "([^"]+)"',config,re.M)
    require(row['status']=='PASS' and row['rc']==0,'server status')
    elf=dynamic(log)
    require(set(row['elf'])==set(elf)=={'Xorg','modesetting_drv.so','libglamoregl.so'},'outputs')
    for name,obj in elf.items():
        require(len(bytes.fromhex(row['elf'][name]))==32,name)
        obj['sha256']=row['elf'][name]
        if name!='Xorg':
            require(obj['soname']==name,name)
    require({'libdrm.so.2','libpciaccess.so.0','libXfont2.so.2'}<=set(elf['Xorg']['needed']),'server')
    require({'libgbm.so.1','libepoxy.so.0'}<=set(elf['libglamoregl.so']['needed']),'Glamor')
    exports=['modesettingModuleData','glamoreglModuleData','glamor_egl_init',
             'glamor_egl_create_textured_pixmap_from_gbm_bo']
    for symbol in exports:
        require(re.search(r'^[0-9a-f]+ [DT] '+symbol+'$',log,re.M),symbol)
    return dict(elf=elf,flags=list(flags),exports=exports,drivers=drivers,
                glx_dri='#define GLX_DRI 1' in config.splitlines(),runtime='NOT TESTED')


def compare(mesa_ev,xorg_ev,moved=False):
    dep=server(xorg_ev)
    _,log=read(mesa_ev,'mesa')
    mesa_dir,=re.findall(r'^ +Driver dir +: (\S+)',log,re.M)
    def versions(folder):
        row,_=read(folder,'final')
        return {k:row['pkg'][k] for k in ('libdrm','gl','egl','gbm')}
    dep.update(mesa_directory=mesa_dir,mesa_prefix=versions(mesa_ev),
               xorg_prefix=versions(xorg_ev))
    expected=mesa_dir
    if moved:
        root=Path('/var/tmp/oi-gpu.native/components')
        require(mesa_dir==str(root/'prefix/lib/dri'),'Mesa install directory')
        expected=str(root/'relocated9/lib/dri')
    dep['consistent']=dep['drivers']==expected and dep['mesa_prefix']==dep['xorg_prefix']
    return dep


def joint(ev,moved=False):
    result=compare(ev,ev,moved)
    row,text=read(ev,'desktop')
    require(row['status']=='PASS' and result['consistent'] and result['drivers']==row['dri'],'DRI path')
    require(result['mesa_prefix']==dict(libdrm='2.4.134',egl='26.2.7',gl='26.2.7',gbm='26.2.7'),
            'private versions')
    deps=dynamic(text)
    require(set(deps)=={'desktop-link.so','libgallium-26.2.7.so'},'link evidence')
    require(deps['desktop-link.so']['needed']==row['needed'] and
            {'libdrm.so.2','libgbm.so.1','libEGL.so.1','libGL.so.1'}<=set(row['needed']),
            'link imports')
    require(all(len(bytes.fromhex(row[k]))==32 for k in ('gallium','test_elf')),'hashes')
    for s in ('glGetString','glXQueryVersion','eglQueryString','eglGetDisplay','gbm_create_device',
              'gbm_bo_get_width','drmModeGetResources'):
        require(re.search(r'\bU\s+'+s+r'(?:@[^\s]+)?$',text,re.M),s)
    result.update(probe=deps,gallium=row['gallium'],test_elf=row['test_elf'])
    return result


def private_paths(logs):
    """Check original command lines, values printed by pkg-config and ELF paths."""
    root='/var/tmp/oi-gpu.native/components/prefix/lib'
    expected={'mesa':{'iris_dri.so','libGL.so.1','libEGL.so.1','libgbm.so.1'},
              'xorg':{'Xorg','modesetting_drv.so','libglamoregl.so'},
              'desktop':{'desktop-link.so','libgallium-26.2.7.so'}}
    paths={}
    pkg={}
    link=[]
    for group,names in expected.items():
        lines=logs[group].splitlines()
        elf=None
        seen=set()
        for i,line in enumerate(lines):
            if ' $ [' in line:
                argv=ast.literal_eval(line.split(' $ ',1)[1])
                elf=None
                if argv[:2]==['elfdump','-d']:
                    elf=Path(argv[2]).name
                    require(elf in names and elf not in seen,'unexpected '+elf)
                    seen.add(elf)
                if group=='desktop':
                    if argv[0]=='gcc':
                        link.append(argv)
                    if argv[:2]==['pkg-config','--variable=pcfiledir']:
                        require(argv[2] not in pkg and i+1<len(lines),'duplicate or missing .pc')
                        pkg[argv[2]]=lines[i+1]
            elif elf and re.match(r'^\s*\[\d+\]\s+RUNPATH\s+',line):
                parts=line.split()[-1].split(':')
                require(elf not in paths and root in parts and '' not in parts,'RUNPATH '+elf)
                paths[elf]=parts
        require(seen==names and seen<=set(paths),group+' ELF inventory')
    require(pkg==dict.fromkeys(('egl','gl','gbm'),root+'/pkgconfig'),'private .pc')
    libraries=[root+'/'+n for n in ('libGL.so.1','libEGL.so.1','libgbm.so.1','libdrm.so.2')]
    require(len(link)==1 and '-Wl,-z,defs' in link[0] and link[0][-6:-2]==libraries,
            'exact libraries')
    return dict(pc=pkg,link=libraries,runpath=paths,relocatable='UNVERIFIED')


def path_audit(ev):
    logs={key:read(ev,key)[1] for key in ('mesa','xorg','desktop')}
    output=private_paths(logs)
    output['rejected']=[]
    for name,key,before in [('system GBM','desktop','/prefix/lib/libgbm.so.1'),
                            ('wrong .pc','desktop','/prefix/lib/pkgconfig'),
                            ('no defs','desktop','-Wl,-z,defs'),
                            ('no Xorg path','xorg','RUNPATH'),
                            ('no Mesa path','mesa','RUNPATH')]:
        try:
            private_paths({**logs,key:logs[key].replace(before,'/discarded')})
        except ValueError:
            output['rejected'].append(name)
        else:
            raise ValueError('accepted '+name)
    return output
