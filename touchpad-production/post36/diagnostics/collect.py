"""Passive collection only. No driver device is opened by this process."""
from pathlib import Path
import collections,datetime,hashlib,os,re,signal,stat,subprocess as sp,sys,tarfile,time
HERE=Path(__file__).resolve().parent
phases=[(3,'Покой'),(7,'Водите одним пальцем по тачпаду'),
        (5,'Нажимайте слева внизу'),(5,'Нажимайте справа внизу'),
        (4,'Двигайте только USB-мышь, если она подключена'),(2,'Покой')]

def syscall(pairs):
    cond=' || '.join('(pid == %d && arg0 == %d)'%pair for pair in pairs)
    if not cond:return ''
    return '''#pragma D option quiet
#pragma D option bufsize=4m
syscall::read:entry /('''+cond+''') && n < 18000/
{ self->fd=arg0+1; self->n=arg2; }
syscall::read:return /self->fd/
{ n++; printf("READ %d %d %d %d %d\\n",timestamp,pid,self->fd-1,self->n,(int64_t)arg0); self->fd=0; self->n=0; }
tick-30s { exit(0); }
'''

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(name,cmd,env=None):
    f=out/name
    try:
        p=sp.run(cmd,stdout=sp.PIPE,stderr=sp.PIPE,timeout=12,env=env)
        f.write_bytes(p.stdout);(out/(name+'.err')).write_bytes(p.stderr)
        result(name,p.returncode)
        return p.stdout.decode(errors='replace')
    except (OSError,sp.TimeoutExpired) as e:
        result(name,repr(e));return ''

def result(name,rc):
    with (out/'status.txt').open('a') as f:print(name,rc,file=f)

def snap(tag):
    nodes={};selected=[]
    for f in [Path('/dev/chuwipad'),Path('/dev/mouse')]+list(Path('/dev/usb').glob('hid*')):
        try:
            st=f.stat()
            if stat.S_ISCHR(st.st_mode):
                nodes[st.st_rdev]=str(f)
                result(tag+' '+str(f),(os.major(st.st_rdev),os.minor(st.st_rdev),st.st_uid,oct(st.st_mode&0o777)))
        except OSError as e:result(tag,str(e))
    for pid in run(tag+'-pids',['pgrep','-x','Xorg']).split():
        if not pid.isdigit():continue
        try:
            for f in (Path('/proc')/pid/'path').iterdir():
                if not f.name.isdigit():continue
                try:
                    st=f.stat()
                    if stat.S_ISCHR(st.st_mode) and st.st_rdev in nodes:
                        selected.append((int(pid),int(f.name)))
                        result(tag+' Xorg '+pid+' FD '+f.name,nodes[st.st_rdev])
                except OSError:pass
            args=sp.check_output(['pargs',pid],timeout=5).decode(errors='replace')
            argv=re.findall(r'^argv\[\d+\]:\s*(.*)$',args,re.M)
            display=next((v for v in argv if re.fullmatch(r':\d+(\.\d+)?',v)),None)
            if not display:
                result(tag+' display','unknown');continue
            env=dict(os.environ,DISPLAY=display)
            if '-auth' in argv and argv.index('-auth')+1<len(argv):
                env['XAUTHORITY']=argv[argv.index('-auth')+1]
            xi=run(tag+'-xi-'+pid,['xinput','list','--short'],env)
            for line in xi.splitlines():
                match=re.search(r'id=(\d+).*slave\s+pointer',line,re.I)
                if match and 'XTEST' not in line:
                    i=match.group(1)
                    run(tag+'-props-'+pid+'-'+i,['xinput','list-props',i],env)
            file=Path('/var/log/Xorg.'+display[1:].split('.')[0]+'.log')
            if file.is_file():
                (out/(tag+'-xlog-'+pid)).write_text('\n'.join(l for l in file.read_text(errors='replace').splitlines()
                    if re.search('chuwipad|XXXX0000|VUID|usbms|/dev/usb/hid|config/hal|[Mm]ouse',l))[-24000:])
        except (OSError,sp.SubprocessError) as e:result(tag+' Xorg',str(e))
    try:
        hal=sp.check_output(['lshal'],timeout=12,stderr=sp.STDOUT).decode(errors='replace')
        (out/(tag+'-hal')).write_text('\n'.join(b for b in hal.split('\n\n')
            if any(k in b for k in ('XXXX0000','input.mouse','chuwipad')))[:48000])
    except (OSError,sp.SubprocessError) as e:result(tag+' hal',str(e))
    return selected

def main():
    global out
    if os.geteuid()!=0:sys.exit('Требуется root')
    os.umask(0o077)
    out=Path('/var/tmp')/datetime.datetime.utcnow().strftime('CHUWI-P40-%Y%m%dT%H%M%SZ')
    out.mkdir(mode=0o700)
    run('uname',['uname','-a'])
    for line in (HERE/'installed.sha256').read_text().splitlines():
        want,name=line.split()
        try:
            got=sha(Path(name));result(name,('OK ' if want==got else 'MISMATCH ')+got)
        except OSError as e:result(name,str(e))
    pairs=snap('before')
    scripts={n:(HERE/(n+'.d')).read_text() for n in ('route','transport')}
    if pairs:scripts['reads']=syscall(pairs)
    else:result('reads','NO_MATCHING_FD')
    jobs={}
    for name,src in scripts.items():
        path=out/(name+'.d');path.write_text(src)
        run(name+'-compile',['/usr/sbin/dtrace','-e','-s',str(path)])
        if (out/'status.txt').read_text().splitlines()[-1]==name+'-compile 0':
            jobs[name]=path
    group={}
    try:
        for name,path in jobs.items():
            with (out/(name+'.txt')).open('wb') as stdout,(out/(name+'.err')).open('wb') as err:
                group[name]=sp.Popen(['/usr/sbin/dtrace','-s',str(path)],stdout=stdout,stderr=err,start_new_session=True)
        time.sleep(2)
        for seconds,action in phases:
            print(action,'—',seconds,'с',flush=True)
            result('phase '+str(time.monotonic_ns()),action)
            time.sleep(seconds)
    finally:
        deadline=time.monotonic()+8
        for name,p in group.items():
            try:p.wait(timeout=max(0,deadline-time.monotonic()))
            except sp.TimeoutExpired:
                os.killpg(p.pid,signal.SIGINT)
                try:p.wait(timeout=3)
                except sp.TimeoutExpired:p.kill();p.wait()
            result(name,p.returncode)
    snap('after')
    for name in group:
        rows=[l.split() for l in (out/(name+'.txt')).read_text(errors='replace').splitlines() if l.strip()]
        result(name+' totals',dict(collections.Counter(x[0] for x in rows)))
        if name=='route':
            result('buttons',dict(collections.Counter((x[3],x[4]) for x in rows
                if len(x)==5 and x[0]=='SEND' and x[3] in ('32544','32546'))))
    files=sorted(out.iterdir())
    (out/'SHA256SUMS').write_text(''.join(sha(f)+'  '+f.name+'\n' for f in files))
    archive=out.with_suffix('.tar.gz')
    with tarfile.open(archive,'w:gz') as tar:tar.add(out,arcname=out.name)
    print('Готов архив диагностики',archive,sha(archive))

if __name__=='__main__':main()
