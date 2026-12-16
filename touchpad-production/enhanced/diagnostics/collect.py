"""Passive collection only. No driver device is opened by this process."""
from pathlib import Path
import collections,datetime,hashlib,os,re,signal,stat,subprocess as sp,sys,tarfile,time
HERE=Path(__file__).resolve().parent
phases=[(3,'Покой, уберите руки'),
        (6,'Водите одним пальцем, поднимите его и проверьте отсутствие клика'),
        (4,'Нажимайте физическую кнопку слева внизу и отпускайте'),
        (4,'Нажимайте физическую кнопку справа внизу и отпускайте'),
        (8,'Удерживайте левую кнопку и тем же пальцем выделяйте текст. Отпустите кнопку'),
        (12,'Удерживайте кнопку снизу слева, вторым пальцем выделяйте текст. Поднимите второй палец и продолжите. В конце отпустите кнопку'),
        (7,'Без нажатия ведите два пальца вверх, медленно и быстрее'),
        (7,'Без нажатия ведите два пальца вниз, медленно и быстрее'),
        (7,'Чередуйте движение одним пальцем и прокрутку двумя'),
        (10,'Уберите пальцы. Несколько раз легко коснитесь одним пальцем, каждый раз сразу поднимайте его. Делайте паузу в секунду, кнопку не нажимайте'),
        (5,'Двигайте только внешнюю USB-мышь, если подключена'),
        (4,'Покой, уберите руки')]

def unpack(line):
    kind,ts,poll,data=line.split()
    assert kind=='WIRE'
    b=bytes.fromhex(data)
    if len(b)!=32 or b[:3]!=bytes((32,0,1)):return []
    rows=[]
    for i in range(5):
        off=3+5*i
        f=b[off]
        rows.append((ts,poll,b[28],b[29]&7,i,f>>4,f&1,(f>>1)&1,
                     int(f&3==3),int.from_bytes(b[off+1:off+3],'little'),
                     int.from_bytes(b[off+3:off+5],'little'),int.from_bytes(b[30:],'little')))
    return rows

def logs():
    for name,args in [('messages',['tail','-n','2000','/var/adm/messages']),('dmesg',['dmesg'])]:
        try:
            txt=sp.check_output(args,timeout=10,stderr=sp.STDOUT).decode(errors='replace')
            lines=[l for l in txt.splitlines() if re.search(
                r'tp_iichid|chuwi|XXXX0000|lpss|i2cnex|chuwipad|hid|panic|WARNING|fault|Xorg|hal[d:]|shutdown',l,re.I)]
            (out/(name+'.log')).write_text('\n'.join(lines)[-96000:])
        except (OSError,sp.SubprocessError) as e:result(name,str(e))

def syscall(pairs):
    cond=' || '.join('(pid == %d && arg0 == %d)'%pair for pair in pairs)
    if not cond:return ''
    return '''#pragma D option quiet
#pragma D option bufsize=4m
BEGIN { n = 0; }
syscall::read:entry /('''+cond+''') && n < 64000/
{ self->fd=arg0+1; self->requested=arg2; }
syscall::read:return /self->fd/
{ n++; printf("READ %d %d %d %d %d\\n",timestamp,pid,self->fd-1,self->requested,(int64_t)arg0); self->fd=0; self->requested=0; }
tick-82s { exit(0); }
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
    out=Path('/var/tmp')/datetime.datetime.utcnow().strftime('CHUWI-P45-%Y%m%dT%H%M%SZ')
    out.mkdir(mode=0o700)
    run('uname',['uname','-a'])
    for line in (HERE/'installed.sha256').read_text().splitlines():
        want,name=line.split()
        try:
            got=sha(Path(name));result(name,('OK ' if want==got else 'MISMATCH ')+got)
        except OSError as e:result(name,str(e))
    pairs=snap('before')
    (out/'BUILD-IDENTITY.txt').write_bytes((HERE/'BUILD-IDENTITY.txt').read_bytes())
    scripts={n:(HERE/(n+'.d')).read_text() for n in ('route','transport')}
    if pairs:scripts['reads']=syscall(pairs)
    else:result('reads','NO_MATCHING_FD')
    jobs={}
    for name,src in scripts.items():
        path=out/(name+'.d');path.write_text(src)
        run(name+'-compile',['/usr/sbin/dtrace','-e','-s',str(path)])
        if (out/'status.txt').read_text().splitlines()[-1]==name+'-compile 0':
            jobs[name]=path
    if len(jobs)!=3:
        print('Внимание! Часть проб недоступна. Остальные результаты будут сохранены.',flush=True)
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
    for rel in ['etc/name_to_major','etc/driver_aliases','etc/minor_perm','etc/devlink.tab','etc/logindevperm','etc/dacf.conf']:
        try:
            for line in (Path('/')/rel).read_text(errors='replace').splitlines():
                if re.search('tp_iichid|chuwipad|XXXX0000|intel_lpss_i2c|i2cnex',line):result(rel,line)
        except OSError as e:result(rel,str(e))
    logs()
    for name in group:
        rows=[l.split() for l in (out/(name+'.txt')).read_text(errors='replace').splitlines() if l.strip()]
        result(name+' totals',dict(collections.Counter(x[0] for x in rows)))
        if name=='transport':
            bad=0
            with (out/'contacts.tsv').open('w') as f:
                print('ns poll count buttons slot id confidence tip active x y scan'.replace(' ','\t'),file=f)
                for row in rows:
                    if row[0]!='WIRE':continue
                    try:
                        for rec in unpack(' '.join(row)):print(*rec,sep='\t',file=f)
                    except (ValueError,AssertionError):bad+=1
            result('broken WIRE',bad)
        if name=='route':
            result('buttons',dict(collections.Counter((x[3],x[4]) for x in rows
                if len(x)==5 and x[0]=='SEND' and x[3] in ('32544','32546'))))
    files=sorted(out.iterdir())
    (out/'SHA256SUMS').write_text(''.join(sha(f)+'  '+f.name+'\n' for f in files))
    archive=out.with_suffix('.tar.gz')
    with tarfile.open(archive,'x:gz') as tar:tar.add(out,arcname=out.name)
    print('Готов архив диагностики',archive,sha(archive))

if __name__=='__main__':main()
