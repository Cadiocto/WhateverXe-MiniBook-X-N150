"""Differential swrast control and a private GLX server in the MATE VM."""
import os,sys,json,shutil,subprocess as sp,traceback,re
from pathlib import Path
import build10,build9,server10,inputs,client11,front12,session10
from git11 import sha,read,require
from build10 import c
ROOT=c.ROOT
P=ROOT/'prefix'
OLD=c.GPU/'run011'
SERVER=ROOT/'xorg-server-21.1.25'
ADDITIONAL={'portmesa','drmport','mesa-26.2.7','libdrm-2.4.134'}
DEPS={k for k,v in inputs.DEPS.items() if v['repo']=='portmesa'}
PYDEPS={k for k in inputs.focus_stage.EXTRA if not k.startswith('util-')}


def collect(root,ev):
    extra=ev/'mesa-inputs'
    extra.mkdir()
    folder=root/'extra12'
    inputs.prepare(folder,extra,only=ADDITIONAL|DEPS|PYDEPS)
    verify(ev)
    for src in folder.iterdir():
        require(not (root/src.name).exists(),'duplicate inputs')
        src.rename(root/src.name)
    folder.rmdir()
    inputs.verify_recipes(root)


def verify(ev):
    extra=ev/'mesa-inputs'
    pins=read(extra/'component-sources.json')
    require(set(pins)==ADDITIONAL,'components')
    for k,item in pins.items():
        if k in inputs.stage.TREES:
            require(item['revision']==inputs.stage.PINS[k]['sha'] and item['tree']==inputs.stage.TREES[k],k)
        else:require(item['sha256']==inputs.stage.DIST[k][1],k)
    require(read(extra/'r8-inputs.json')=={k:dict(status='PINNED',**inputs.DEPS[k]) for k in DEPS},'inputs')
    require({k:v['sha256'] for k,v in read(extra/'userland-deps.json').items()}==
            {k:inputs.focus_stage.EXTRA[k] for k in PYDEPS},'Python pins')


class Joint(build10.Session):
    stages=('R12-J01','R12-J02',)
    runtime_dri=P/'lib/dri'

    def patches(self,src,*args):
        if src.name=='mesa-26.2.7':
            # Verify upstream before the pinned OpenIndiana shmat patch.
            front12.apply(src,self.evidence,c.build.port.edit)
            front12.release(src,self.evidence,c.build.port.edit)
        super().patches(src,*args)

    def run(self,cwd,*args):
        if cwd==SERVER and args[0]=='./configure':
            with (self.evidence/'server12.diff').open('w') as stream:
                server10.apply(cwd,stream,c.build.port.edit)
            args+=('--with-module-dir='+str(P/'lib/xorg/modules'),'--with-serverconfig-path='+str(P/'lib/xorg'),
                   '--with-xkb-path='+str(P/'share/X11/xkb'),'--with-default-xkb-rules=evdev',
                   '--with-default-xkb-layout=us,ru','--with-default-xkb-model=pc105',
                   '--with-default-xkb-options=grp:alt_shift_toggle',
                   '--disable-config-udev','--disable-config-hal','--without-dtrace')
        return build9.Unified.run(self,cwd,*args)


def stack(ev):
    inputs.verify_recipes(ROOT)
    b=Joint(ROOT,ev)
    # No GmmLib, VA, iHD, HAL target server or full relocation.
    steps=['libdrm','ninja',*c.build.A_DEPS,'mesa','macros',*c.build.X_DEPS,'xorg']
    b.execute('UNIFIED',steps=steps)
    require(all(b.rows[k]['status']=='PASS' for k in steps),'desktop libraries')
    for dst,src in c.MODULES.items():
        (P/dst).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(SERVER/'hw/xfree86'/src,P/dst)
    require((P/'lib/dri/swrast_dri.so').samefile(P/'lib/dri/iris_dri.so'),'private driver links')
    return b


def generate(folder):
    src=folder/'client12.c'
    client11.generate(src)
    data=src.read_text()
    name='"/var/tmp/oi-gpu.native/components/relocated9/home/.Xauthority"'
    require(data.count(name)==1,'authority')
    # Preserve exact cookies and input, allowing only the two disposable homes.
    auth='''(getenv("HOME") && !strcmp(getenv("HOME"),"/var/tmp/oi-gpu.native/components/desk-1") ?
            "/var/tmp/oi-gpu.native/components/desk-1/.Xauthority" :
            "/var/tmp/oi-gpu.native/components/desk-2/.Xauthority")'''
    anchor='    glXDestroyContext(d,ctx);'
    require(data.count(anchor)==1,'GLX re-entry')
    data=data.replace(anchor,'''    {
        REQUIRE(glXMakeCurrent(d,w,ctx));
        glClearColor(0,1,1,1);
        glClear(GL_COLOR_BUFFER_BIT);
        REQUIRE(glGetError()==GL_NO_ERROR);
        REQUIRE(glXMakeCurrent(d,None,NULL));
        XImage *last=XGetImage(d,w,2,2,1,1,AllPlanes,ZPixmap);
        REQUIRE(last && (XGetPixel(last,0,0)&0xffffffUL)==0xffff);
        XDestroyImage(last);
        puts("REBIND cyan PASS");
    }
'''+anchor)
    src.write_text(data.replace(name,auth))
    probe=(OLD/'probe11.h').read_text()
    for key,tag in [('            glClear(GL_COLOR_BUFFER_BIT);','clear'),
                    ('            glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);','read')]:
        require(probe.count(key)==1,tag)
        probe=probe.replace(key,'            fprintf(stderr,"GL12 '+tag+' %d %d %d %d %06x\\n",sync,n,x,y,c);\n'+key)
    (folder/'probe11.h').write_text(probe)
    return src


def tools(b,report):
    src=generate(ROOT)
    b.run(ROOT,'gcc','-m64','-std=gnu11','-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS',
          '-D_REENTRANT','-DXTHREADS','-DXUSE_MTSAFE_API','-I'+str(b.include),
          '-Wall','-Werror',src,'-Wl,-z,defs','-Wl,-R'+str(b.lib),b.lib/'libGL.so.1',
          '-lXtst','-lX11','-lxcb-present','-lxcb','-o',P/'bin/client12')
    report['gl']={str(P/path):sha(P/path) for path in [*c.MODULES,'bin/client12','lib/libGL.so.1',
        'lib/libEGL.so.1','lib/libdrm.so.2','lib/libgallium-26.2.7.so','lib/dri/swrast_dri.so']}
    for path in report['gl']:
        b.run(ROOT,'elfdump','-p','-d',path)


def glx(b,name,result,base,creds):
    # Before starting MATE, on the very same X server and live keymap.
    for mode in ('reference','candidate'):
        env=dict(base,DISPLAY=':910',OI12_TRACE='1')
        if mode=='reference':env['OI12_REFERENCE']='1'
        key=name+'-'+mode
        log=b.evidence/(key+'.log')
        result[mode]=r={}
        try:
            with log.open('wb') as out,sp.Popen([P/'bin/client12'],stdin=sp.PIPE,stdout=out,stderr=sp.STDOUT,
                    cwd=base['HOME'],env=env,**creds) as proc:
                try:
                    r['pid']=proc.pid
                    session10.until(proc,log,b'RGB 255 0 255 PASS')
                    for tool in ('pldd','pcred'):
                        data=sp.check_output(['/usr/bin/'+tool,str(proc.pid)],timeout=12)
                        (b.evidence/(key+'-'+tool+'.log')).write_bytes(data)
                        if tool=='pldd':
                            r['bindings']={str(p):sha(p) for p in map(Path,data.decode().splitlines()[1:])
                                           if p.is_absolute() and p.is_file()}
                    proc.communicate(b'q',timeout=15)
                finally:
                    r['rc']=session10.stop(proc)
        except Exception as exc:
            r['error']=str(exc)
            traceback.print_exc()


def check(text,mode,trace=True):
    lines=text.splitlines()
    def exact(prefix,want):
        require([v for v in lines if v.startswith(prefix)]==[want],prefix)
    require(not any(k in text for k in ('X Error','BadShmSeg','XIO:','failed request','FIRST_DIFF')),'X11 or raster error')
    exact('BUFFERS ','BUFFERS double=0 draw=1028 read=1028 error=0')
    exact('RENDERER=','RENDERER=softpipe version=3.3 (Compatibility Profile) Mesa 26.2.7 direct=1')
    exact('EXT DRI3 ','EXT DRI3 0')
    exact('CLOSE ','CLOSE PASS')
    from jointgate12 import present_fields
    require(present_fields(text),'Present fields')
    stats=client11.raster(text)
    require(stats['scissor_mismatch']==([10,0] if mode=='reference' else [0,0]),'unexpected mismatch')
    if mode=='reference':
        require(all(l.split()[6:]==['ff00ff','0'] for l in lines if l.startswith('SCISSOR 0 ')),'reference pixels')
    if trace:
        markers=[s for s in lines if s.startswith('GL12 ')]
        require(len(markers)==40 and all(markers[2*i].replace(' clear ',' read ')==markers[2*i+1]
                         and markers[2*i].startswith('GL12 clear ') for i in range(20)),'markers')
        stats['calls']={k:sum(l.startswith(k+' ') for l in lines) for k in
            ('SP12 request','SP12 resolved','DT12 map','DT12 get','DT12 put','DT12 unmap')}
        require(all(stats['calls'][k] for k in ('SP12 request','SP12 resolved','DT12 map','DT12 unmap')),'missing trace')
    return stats


def validate(ev,r):
    verify(ev)
    prior=[]
    for i,rec in enumerate(r['runs'],1):
        for key in ('reference','candidate'):
            name=f'desk-{i}-'+key
            sample=rec[key]
            row={'mode':key,'session':i,'result':'FAIL'}
            try:
                require(sample['rc']==0 and 'error' not in sample,'client lifecycle')
                server10.credentials((ev/(name+'-pcred.log')).read_text(),sample['pid'],rec['uid'])
                libs=(ev/(name+'-pldd.log')).read_text().splitlines()
                require(libs[0].startswith(str(sample['pid'])+':') and str(P/'bin/client12') in libs[0],'client PID')
                require(all(s in sample['bindings'] for s in libs[1:] if s.startswith('/')),'pldd')
                for target in (sample,rec):
                    files=target['bindings']
                    for n in ('libGL.so','libgallium-26.2.7.so','libdrm.so'):
                        entries=[path for path in files if Path(path).name.startswith(n)]
                        require(len(entries)==1 and entries[0].startswith(str(P/'lib')+'/') and
                                files[entries[0]] in r['gl'].values(),'private '+n)
                row.update(check((ev/(name+'.log')).read_text(errors='replace'),key))
                if key=='candidate' and read(ev/'request.json')['stage']!='R12-J01':
                    from jointgate12 import lifetime
                    require(lifetime((ev/(name+'.log')).read_text()),'swrast lifetime')
                row['result']='PASS'
            except (ValueError,KeyError,OSError) as exc:row['error']=str(exc)
            prior.append(row)
    return prior
