"""Independent disposable-disk trial. No boot changes on the runner or a real PC."""
import concurrent.futures as cf
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import struct
import subprocess as sp
import sys
import time
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parent))
import console_pixels
import release_pixels

CI = Path(__file__).resolve().parents[4] / "ci"
IMAGE = "openindiana-202610-build.qcow2"
HASH = "9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82"
ESP = uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le
REPORT = Path("evidence/return.json")
STATE = dict(physical_gpu=False, candidate_installed=False, network=False, runs=[])


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def record(**fields):
    STATE.update(fields)
    REPORT.write_text(json.dumps(STATE, indent=2, sort_keys=True)+'\n')


def has_esp(header):
    if header[512:520] != b'EFI PART':
        return False
    start, count, size = struct.unpack_from('<QII', header, 512+72)
    check(start >= 2 and 0 < count <= 4096 and 128 <= size <= 1024
          and start*512+count*size <= len(header), 'GPT directory outside preview')
    return any(header[k:k+16] == ESP for k in range(start*512, start*512+count*size, size))


def stage(root):
    root.mkdir()
    sys.path.insert(0, str(CI))
    from prepare import get, P
    check(P['release'] == '2.1.6', 'unexpected release')
    parts = [IMAGE+'.zst'+s for s in ('','.1','.2')]
    pins = dict(P['image'])
    host = 'https://github.com/anyvm-org/openindiana-builder/releases/download/v2.1.6/'
    with cf.ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda p: get(host+p,root/p,pins[p]), parts))
    with sp.Popen(['zstd','-dq','-o',root/IMAGE,'-'], stdin=sp.PIPE) as z:
        for name in parts:
            with (root/name).open('rb') as f:
                shutil.copyfileobj(f,z.stdin,1<<20)
        z.stdin.close()
        check(z.wait()==0, 'unpack')
    check(sha(root/IMAGE)==HASH, 'stock source SHA differs from OI 3')
    (root/IMAGE).chmod(0o444)
    for name in parts:
        (root/name).unlink()
    record(image=HASH, status='staged')


# c893 usr/src/cmd/svc/milestone/make-console-login-xml emits a hostname
# followed by "console login:" or "vtN login:". Reject history and errors
# even when the previous boot left a real prompt earlier on screen.
PROMPT = re.compile(
    r'(?!(?:last|failed|previous|invalid|remote|automatic|incorrect|bad|error)\s)'
    r'(?:[\w.-]+[ \t]+(?:(?P<tty>console|vt[0-9]+)[ \t]+)?)?login[ \t]*:')


def clean(text):
    return re.sub(r'\x1b\[[0-9;?]*[ -/]*[@-~]', '', text).lower()


def prompt_kind(text, screen=False):
    lines=clean(text).strip().splitlines()
    if not lines:
        return 'blank'
    last=lines[-1].strip()
    # A cursor is a possible rendering artifact on a stock, input-free
    # framebuffer. Never trim typed characters from the serial stream.
    cursor=screen and last.endswith(('_','█','▉','▌','▁'))
    m=PROMPT.fullmatch(last[:-1].rstrip() if cursor else last)
    if m and m['tty']:
        return 'console' if m['tty']=='console' else 'vt'
    if m and not cursor:
        return 'plain'
    if re.search(r'\blogin\b',last):
        if re.search(r'\blogin[ \t]*:',last):
            return 'rejected-login'
        return 'other-login'
    return 'earlier-login' if any('login:' in row for row in lines[:-1]) else 'none'


def markers(text, screen=False):
    text = clean(text)
    m = set()
    if re.search(r'\bopenindiana\b',text):
        m.add('os')
    if re.search(r'welcome to openindiana|boot multi.?user|loading .*kernel|illumos .*loader|autoboot|boot in .*second|/platform/i86pc/kernel|loading .*unix|loading .*boot_archive|booting .{0,6}zfs:', text):
        m.add('loader')
    if re.search(r'sunos release 5[.]11\b|illumos version|svc.startd:|configuring devices|copyright.*oxide computer',text):
        m.add('kernel')
    if prompt_kind(text,screen) in ('plain','console','vt'):
        m.add('login')
    if re.search(r'\bpanic\s*[:\[(]|kernel panic|cannot mount root|failed to mount root|automatic system recovery',text):
        m.add('panic')
    return m


def magnify(ppm):
    # QMP P6. Double the complete page, preserving every row and column.
    # Cropping just the prompt could silently drop subsequent diagnostics.
    raw=Path(ppm).read_bytes()
    header=re.match(rb'P6\s+(\d{1,4})\s+(\d{1,4})\s+255\s',raw)
    if not header:
        return None
    w,h=map(int,header.groups())
    if not (0<w<=2048 and 0<h<=1536 and len(raw)-header.end()==w*h*3):
        return None
    enlarged=bytearray(f'P6\n{2*w} {2*h}\n255\n'.encode())
    row=bytearray(6*w)
    for pos in range(header.end(),len(raw),3*w):
        for ch in range(3):
            row[ch::6]=row[ch+3::6]=raw[pos+ch:pos+3*w:3]
        enlarged.extend(row)
        enlarged.extend(row)
    return bytes(enlarged)


def ocr(ppm, pixels=None, mode=6, trace=None):
    try:
        result=sp.run(['tesseract',ppm if pixels is None else 'stdin','stdout','--psm',str(mode)],
                      env=dict(os.environ,OMP_THREAD_LIMIT='1',OMP_NUM_THREADS='1'),
                      input=pixels,capture_output=True,timeout=4)
        if result.returncode==0:
            return result.stdout.decode(errors='replace')
        if trace is not None:
            trace['reason']='ocr-failed'
    except sp.TimeoutExpired:
        if trace is not None:
            trace['reason']='ocr-timeout'
    return None


def trailing(text):
    """Diagnose an obscured prompt without recording any terminal contents."""
    lines=[row.strip() for row in clean(text).splitlines() if row.strip()]
    indices=[i for i,row in enumerate(lines) if 'login:' in row]
    if not indices:
        return 'absent'
    i=indices[-1]
    kind=prompt_kind(lines[i],True)
    rest=lines[i+1:]
    if not rest:
        return 'last-'+kind
    if len(rest)==1 and rest[0] in ('_', '█', '▉', '▌', '▁'):
        tail='cursor'
    elif any(re.search(r'panic|error|failed|invalid|password|not ready|denied|fatal|login|[#$>]$',x)
             for x in rest):
        tail='diagnostic'
    elif all(re.match(r'(?:[a-z]{3} +[0-9]+ +[0-9]+:|[0-9]+:|notice:|warning:|svc[.])',x)
             for x in rest):
        tail='notice'
    else:
        tail='other'
    return kind+'-'+tail


# v2.1.6 hooks/vm_finalize.sh starts a console session on the default
# terminal. Observe it passively. Never issue keystrokes or commands.
def session(text):
    lines=clean(text).strip().splitlines()
    if not lines:
        return 'blank'
    last=lines[-1].strip()
    if re.search(r'panic|error|failed|password:|denied|fatal|not ready|resetting',last):
        return 'diagnostic'
    if re.fullmatch(r'root\s*@\s*openindiana\s*:\s*(?:~|/root|/)\s*#\s*[_█▉▌▁]?',last):
        return 'shell'
    if re.search(r'\broot',last):
        return 'root-'+('host' if 'openindiana' in last else 'other')+('-hash' if '#' in last else '-nohash')
    if 'openindiana' in last:
        return 'hostname'
    if '#' in last:
        return 'hash'
    return 'other'


def tail_categories(text):
    """Fixed labels only. No raw screen text, serial fragments or prompt names."""
    patterns=(
        ('history',r'last\s+login'),
        ('error',r'failed|denied|fatal|error|panic|invalid'),
        ('system',r'sunos|illumos|copyright|openindiana'),
        ('notice',r'notice|warning|svc[.]|dhcp|network|link is'),
        ('shell',r'\broot|@|#|[$]'),
        ('cursor',r'^[_█▉▌▁]$'),
    )
    lines=[x.strip() for x in clean(text).splitlines() if x.strip()]
    return [next((k for k,pat in patterns if re.search(pat,x)),'other') for x in lines[-5:]]


def observe_session(data,found,streak,text,other,ppm):
    stats=data['screen']
    forms=[session(t) for t in (text,other)]
    for prefix,value in zip(('tail1-','tail2-'),forms):
        stats[prefix+value]=stats.get(prefix+value,0)+1
    data['tail_classes']=[tail_categories(t) for t in (text,other)]
    if 'shell' not in forms and console_pixels.match(ppm):
        forms.append('shell')
        stats['pixel-shell']=stats.get('pixel-shell',0)+1
    elif 'shell' not in forms and 'history' in data['tail_classes'][0]:
        # A cropped line can only explain a failure. Never grant a receipt
        # on this output, even if it happens to contain a full prompt.
        trace={}
        stripe=console_pixels.bottom_row(console_pixels.raster(ppm,trace),trace)
        detail=ocr(ppm,stripe,7,trace) if stripe else None
        if not detail:
            # One fixed reason per unavailable stripe, no OCR or guest text.
            reason=trace.setdefault('reason','ocr-empty' if stripe else 'no-stripe')
            key='stripe-cause-'+reason
            stats[key]=stats.get(key,0)+1
            data['stripe_last_unavailable']=trace
        stats_key='stripe-'+(session(detail) if detail else 'unavailable')
        stats[stats_key]=stats.get(stats_key,0)+1
    # A previous login notice, bare # or OS name cannot confirm a session.
    # Require the anchored stock prompt on distinct fresh full screenshots.
    if 'panic' in found or 'shell' not in forms or 'diagnostic' in forms:
        return
    if data.get('mode')!='cold' or not data.get('single_overlay'):
        return
    data['session_frames']=streak+1
    if streak:
        found.add('console-session')


def screen_markers(ppm, data, retry=False):
    # Only fixed categories and counts are recorded. Never persist screen
    # contents, extracted text, guest names or serial input in the report.
    streak=data.pop('session_frames',0)
    text=ocr(ppm)
    if text is None:
        data['missing_frames']=data.get('missing_frames',0)+1
        return set()
    stats=data.setdefault('screen',{})
    kind=prompt_kind(text,True)
    stats[kind]=stats.get(kind,0)+1
    found=markers(text,True)
    if kind=='earlier-login':
        detail='tail-'+trailing(text)
        stats[detail]=stats.get(detail,0)+1
    if not retry or found.intersection(('login','panic')) or kind=='rejected-login':
        return found
    pixels=magnify(ppm)
    other=ocr(ppm,pixels) if pixels is not None else None
    if other is None:
        stats['retry-missed']=stats.get('retry-missed',0)+1
        return found
    prev=kind
    kind=prompt_kind(other,True)
    stats['retry-'+kind]=stats.get('retry-'+kind,0)+1
    if 'panic' in markers(other,True):
        found.add('panic')
    elif prev!='earlier-login' and kind in ('console','vt'):
        found.add('login')
    else:
        observe_session(data,found,streak,text,other,ppm)
    return found


def goal(mode, seen):
    if 'panic' in seen:
        return False
    if mode!='cold' and 'console-session' in seen:
        return False
    if mode=='at-loader':
        return {'loader','os'} <= seen and not seen.intersection(('kernel','login'))
    if mode=='after-kernel':
        return {'kernel','os'} <= seen and 'login' not in seen
    return (mode=='cold' and {'kernel','os'} <= seen and
            bool(seen.intersection(('login','console-session'))))


def running(status):
    # QEMU can stay alive after a guest shutdown or an I/O error.
    return status.get('running') is True and status.get('status')=='running'


def vm_args(d, uefi):
    argv=['qemu-system-x86_64','-S','-no-user-config','-no-reboot',
          '-machine','pc,accel=kvm,hpet=off,smm=off,vmport=off',
          '-cpu','host,kvm=on,pmu=off','-smp','2','-m','4096',
          '-nic','none','-display','none','-vga','std','-monitor','none',
          '-serial','file:'+str(d/'guest.txt'),'-qmp','stdio',
          '-drive',f'file={d}/copy.qcow2,format=qcow2,if=none,id=disk0',
          '-device','ich9-ahci,id=ahci0','-device','ide-hd,bus=ahci0.0,drive=disk0']
    if uefi:
        argv+=['-drive','if=pflash,format=raw,unit=0,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
               '-drive','if=pflash,format=raw,unit=1,file='+str(d/'vars.fd')]
    return argv


def qmp(proc,name=None,**args):
    if name:
        proc.stdin.write((json.dumps({'execute':name,'arguments':args})+'\n').encode())
        proc.stdin.flush()
    while True:
        check(select.select([proc.stdout],[],[],12)[0], 'monitor timed out')
        raw=proc.stdout.readline()
        check(raw, 'QEMU exited before the expected monitor reply')
        row=json.loads(raw)
        if 'event' in row:
            continue
        if not name:
            check('QMP' in row, 'QMP banner')
            return
        check('return' in row, 'monitor '+name+' failed')
        return row['return']


def sample_delay(mode,seen,elapsed,frames):
    # During the transition to a console, two full prompts can fit in a
    # single old 5 s gap. Sample more often, never infer a missed prompt.
    if mode=='cold' and {'kernel','os'}<=seen and (frames or elapsed<60):
        return .45
    return 1.2 if elapsed<18 else 5


def check_first_frame(proc,data):
    if data.get('session_frames')!=1:
        return
    if proc.poll() is not None or not running(qmp(proc,'query-status')):
        data.pop('session_frames')
        data['inactive_frames']=data.get('inactive_frames',0)+1
        return
    data['live_first_frames']=data.get('live_first_frames',0)+1


def live_guest(proc):
    return proc.poll() is None and running(qmp(proc,'query-status'))


def capture_pair(proc,current,sampled,deadline):
    # Both samples and all QMP calls belong to the same thread.
    if not live_guest(proc) or time.monotonic()+.45>=deadline:
        return None
    previous=current.with_name('first.ppm')
    current.replace(previous)
    # The gap is measured between complete frames. Raster comparison,
    # QMP and the rename already consumed some of the first frame's life.
    time.sleep(max(0, sampled+.45-time.monotonic()))
    if not live_guest(proc) or time.monotonic()>=deadline:
        return None
    qmp(proc,'screendump',filename=str(current))
    interval=time.monotonic()-sampled
    if not current.is_file() or not .45<=interval<=3 or not live_guest(proc):
        return None
    return previous,interval


def watch_interval(data):
    # Leave the 450 ms confirmation and the absolute sample limit intact.
    # Spend the high-rate part of the budget on the initial transition,
    # not on the long tail of a possibly already missed console.
    return .005 if data.get('watch_frames',0)<550 else .035


def watch_first(proc,current,data,seen,deadline):
    """Observe the transition to PS1 during OCR of the last negative frame."""
    probe=current.with_name('probe.ppm')
    shots=0
    pair=None
    with cf.ThreadPoolExecutor(1) as pool:
        # The worker reads only the original image, never QMP or the probe.
        # Only it updates data until the future joins.
        prior=pool.submit(screen_markers,str(current),data,True)
        # Stop resampling at the verifier's limit. No frame or OCR result
        # can attest both ends of a pair.
        interval=watch_interval(data)
        budget=1000-data.get('watch_frames',0)
        while shots<budget and time.monotonic()+interval<deadline and not cf.wait(
                [prior],timeout=interval).done:
            if not live_guest(proc) or time.monotonic()>=deadline:
                return False,None
            probe.unlink(missing_ok=True)
            qmp(proc,'screendump',filename=str(probe))
            sampled=time.monotonic()
            shots+=1
            if not probe.is_file() or sampled>=deadline:
                return False,None
            if console_pixels.match(probe):
                pair=capture_pair(proc,probe,sampled,deadline)
                if pair is None:
                    return False,None
                break
        seen.update(prior.result())
    data['watch_frames']=data.get('watch_frames',0)+shots
    seen.difference_update(('login','console-session'))
    data.pop('session_frames',None)
    if 'panic' in seen or time.monotonic()>=deadline:
        return False,None
    if pair:
        probe.replace(current)
        data['watch_pairs']=data.get('watch_pairs',0)+1
    return True,pair


def sample_screen(proc,d,data,seen,deadline,watch=False):
    """Use independent QMP frames. A raster hit only schedules a second sample."""
    cold=data['mode']=='cold'
    retry=cold and {'kernel','os'}<=seen
    current=d/'visible.ppm'
    current.unlink(missing_ok=True)
    qmp(proc,'screendump',filename=str(current))
    sampled=time.monotonic()
    if not current.is_file() or sampled>=deadline:
        return False
    frames=[current]
    pair=None
    if retry:
        # Do not carry an OCR-only prompt into another capture.
        data.pop('session_frames',None)
        if console_pixels.match(current):
            pair=capture_pair(proc,current,sampled,deadline)
            if pair is None:
                return False
        elif watch:
            ready,pair=watch_first(proc,current,data,seen,deadline)
            if pair is None:
                return ready
    if pair:
        previous,interval=pair
        frames=[previous,current]
        data['pre_ocr_pairs']=data.get('pre_ocr_pairs',0)+1
        data['last_pair_ms']=round(interval*1000)
        both=console_pixels.match(current)
        if both:
            data['raster_pairs']=data.get('raster_pairs',0)+1
    for path in frames:
        if time.monotonic()>=deadline:
            return False
        if cold:
            seen.difference_update(('login','console-session'))
        seen.update(screen_markers(str(path),data,retry=retry))
        if cold:
            # This image starts a shell automatically. A greeter alone
            # cannot establish the pair of current console prompts.
            seen.discard('login')
        if 'panic' in seen:
            return False
        check_first_frame(proc,data)
        if data.get('inactive_frames') or time.monotonic()>=deadline:
            return False
    if len(frames)==2 and 'console-session' in seen:
        if not both:
            # Even a full OCR text can omit a new line with a lone cursor.
            seen.remove('console-session')
            data.pop('session_frames',None)
        else:
            data['confirmed_pre_ocr_pair']=True
    return True


def rejected_control(proc, ppm, data):
    """Sample a rejected control before QEMU exits. No effect on boot decisions."""
    data['running']=proc.poll() is None and running(qmp(proc,'query-status'))
    screen=data.get('screen',{})
    reasons=sum(v for k,v in screen.items() if k.startswith('stripe-cause-'))
    check(reasons==screen.get('stripe-unavailable',0),'stripe accounting mismatch')
    data['prompt_visible_at_rejection']=console_pixels.match(ppm)
    data['release_visible_at_rejection']=release_pixels.match(ppm)
    lines=console_pixels.raster(ppm)
    if not lines:
        return
    # Last five contiguous foreground bands, newest first. Even a single
    # isolated pixel contributes one row. No coordinates, raw RGB or OCR.
    geometry={'width':len(lines[0]),'height':len(lines),'bands':[]}
    data['last_geometry']=geometry
    i=len(lines)-1
    while i>=0 and len(geometry['bands'])<5:
        end=i
        while i>=0 and 1 not in lines[i]:
            i-=1
        if i<0:
            break
        bottom=i
        while i>=0 and 1 in lines[i]:
            i-=1
        rows=lines[i+1:bottom+1]
        left=min(r.index(1) for r in rows)
        right=max(r.rindex(1) for r in rows)
        geometry['bands'].append({'gap':end-bottom,'height':bottom-i,'width':right-left+1})


def kernel_probe(frame):
    # This worker never touches QMP. A prompt, previous login or bare OS
    # name cannot attest the kernel. Keep the existing marker vocabulary.
    seen=set()
    for mode in (6,11):
        text=ocr(str(frame),mode=mode)
        if text is not None:
            seen.update(markers(text,True))
        if seen.intersection(('kernel','panic')):
            break
    if 'panic' not in seen and 'kernel' not in seen and release_pixels.match(frame):
        seen.update(('kernel','raster-release'))
    return seen.intersection(('os','loader','kernel','panic','raster-release'))


def watch_kernel(proc,d,data,seen,deadline):
    """For persistent OVMF, sample the short banner independently of OCR."""
    pending={}
    last=None
    count=0
    data['banner_probes']=0
    data['banner_repeats']=0
    end=min(deadline, time.monotonic()+45)
    def harvest(jobs):
        for job in jobs:
            observation=job.result()
            if 'raster-release' in observation:
                data['exact_release']=data.get('exact_release',0)+1
            seen.update(observation-{'raster-release'})
            pending.pop(job).unlink()
    with cf.ThreadPoolExecutor(2) as pool:
        while time.monotonic()<end:
            harvest([job for job in pending if job.done()])
            if 'panic' in seen or {'kernel','os'}<=seen:
                break
            if not live_guest(proc):
                return False
            if len(pending)<6:
                frame=d/('boot-%d.ppm'%count)
                qmp(proc,'screendump',filename=str(frame))
                count+=1
                digest=sha(frame)
                if digest!=last:
                    pending[pool.submit(kernel_probe,frame)]=frame
                    data['banner_probes']+=1
                    last=digest
                else:
                    frame.unlink()
                    data['banner_repeats']+=1
            time.sleep(.16)
        harvest(list(pending))
    # A worker may have observed a panic after the kernel. Drain every
    # result, then require a fresh double prompt from the existing sampler.
    return 'panic' not in seen and live_guest(proc) and time.monotonic()<deadline


def run_vm(root, tag, mode, uefi, *, media=None):
    d=root/tag
    d.mkdir()
    if media is not None:
        check(uefi, 'persistent lab requires OVMF')
        media.attach(d, mode)
    else:
        if uefi:
            shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd',d/'vars.fd')
        sp.run(['qemu-img','create','-q','-f','qcow2','-F','qcow2',
                '-b',root/IMAGE,d/'copy.qcow2'],check=True)
    data={'id':tag,'mode':mode,'firmware':'OVMF' if uefi else 'SeaBIOS','ok':False}
    STATE['runs'].append(data)
    record()
    print('Starting',tag,data['firmware'],flush=True)
    seen=set()
    start=time.monotonic()
    # A hosted runner may recreate the KVM device between preflight and a
    # later boot. Repeat the repo's per-user check only on this CI machine.
    if not os.access('/dev/kvm',os.R_OK|os.W_OK):
        check(Path('/dev/kvm').is_char_device(), 'KVM device unavailable')
        sp.run(['sudo','setfacl','-m',f'u:{os.getuid()}:rw','/dev/kvm'],check=True)
    check(os.access('/dev/kvm',os.R_OK|os.W_OK),'runner KVM unavailable')
    with sp.Popen(vm_args(d,uefi),stdin=sp.PIPE,stdout=sp.PIPE,bufsize=0) as p:
        try:
            qmp(p)
            qmp(p,'qmp_capabilities')
            check(qmp(p,'query-kvm')['enabled'], 'KVM required')
            disks=[disk['inserted']['file'] for disk in qmp(p,'query-block')
                   if disk.get('inserted',{}).get('drv')=='qcow2']
            check(disks==[str(d/'copy.qcow2')], 'only the dedicated VM overlay may be attached')
            if media is not None:
                media.confirm(d, mode, qmp(p, 'query-block'), data)
            data['single_overlay']=True
            qmp(p,'cont')
            if mode=='early':
                time.sleep(.04)
                data['running']=p.poll() is None and running(qmp(p,'query-status'))
                data['ok']=data['running']
            else:
                last=-5
                deadline=start+(125 if mode=='cold' else 65)
                if media is not None and mode=='cold':
                    check(watch_kernel(p,d,data,seen,deadline),'persistent kernel observation failed')
                while time.monotonic()<deadline:
                    if p.poll() is not None:
                        break
                    # A stale prompt cannot be combined with a later kernel
                    # banner. Require the prompt in the current sample.
                    if mode=='cold':
                        seen.difference_update(('login','console-session'))
                    s=(d/'guest.txt').read_bytes()[-262144:].decode(errors='replace')
                    seen.update(markers(s))
                    if mode=='cold':
                        seen.discard('login')
                    if 'panic' in seen:
                        break
                    elapsed=time.monotonic()-start
                    delay=sample_delay(mode,seen,elapsed,data.get('session_frames',0))
                    if not goal(mode,seen) and elapsed-last > delay:
                        last=elapsed
                        if not sample_screen(p,d,data,seen,deadline,watch=elapsed<60):
                            break
                        if data.get('session_frames')==1:
                            # Separate screenshots in time even when OCR is slow.
                            last=time.monotonic()-start
                    if 'panic' in seen:
                        break
                    if goal(mode,seen):
                        # A panic arriving on serial while OCR was busy takes
                        # precedence over a previously captured prompt.
                        final=(d/'guest.txt').read_bytes()[-262144:].decode(errors='replace')
                        if 'panic' in markers(final):
                            seen.add('panic')
                            break
                        data['running']=live_guest(p)
                        data['ok']=data['running'] and time.monotonic()<deadline
                        break
                    if mode!='cold' and 'login' in seen:
                        break
                    # Avoid a blind 240 ms slot after every completed OCR.
                    if mode=='cold' and {'kernel','os'}<=seen and elapsed<60:
                        last=-5
                        time.sleep(watch_interval(data))
                    else:
                        time.sleep(.24)
                if mode=='cold' and not data['ok']:
                    rejected_control(p,d/'visible.ppm',data)
        finally:
            # Only the disposable child VM process is stopped. No guest commands.
            if p.poll() is None:
                p.kill()
            p.wait(timeout=15)
            data.update(seconds=round(time.monotonic()-start,2),observations=sorted(seen))
            record()
            print(json.dumps(data),flush=True)
    return data['ok']


def test(root):
    disk=root/IMAGE
    check(disk.is_file() and not disk.is_symlink() and sha(disk)==HASH, 'base image')
    info=json.loads(sp.check_output(['qemu-img','info','--output=json',disk]))
    check(info['format']=='qcow2' and 'backing-filename' not in info, 'independent base')
    sp.run(['qemu-img','dd','-f','qcow2','-O','raw','bs=512','count=2048',
            'if='+str(disk),'of='+str(root/'header')],check=True)
    efi=has_esp((root/'header').read_bytes())
    record(image=HASH, status='running', efi_partition=efi)
    try:
        boot=run_vm(root,'stock-control','cold',efi)
        if not boot and efi:
            # A legacy boot is reported explicitly and cannot qualify EFI.
            efi=False
            boot=run_vm(root,'stock-legacy-control','cold',False)
        check(boot, 'no verified OpenIndiana terminal in control')
        results=[]
        for i,phase in enumerate(('early','at-loader','after-kernel')):
            results.append(run_vm(root,'trial-'+str(i),phase,efi))
            results.append(run_vm(root,'return-'+str(i),'cold',efi))
        results.append(run_vm(root,'repeat-cold','cold',efi))
        check(all(results), 'one or more requested milestones not seen')
    finally:
        same=sha(disk)==HASH
        record(base_unchanged=same)
        check(same,'stock base changed')
    record(status='independent-disk rehearsal only',uefi_path=efi)


if __name__=='__main__':
    check(sys.platform=='linux' and os.environ.get('GITHUB_ACTIONS')=='true'
          and os.environ.get('GITHUB_REPOSITORY')=='Cadiocto/WhateverXe-MiniBook-X-N150'
          and os.environ.get('GITHUB_REF')=='refs/heads/agent/oi-intel-n150-gpu','isolated CI only')
    root=Path(os.environ['RUNNER_TEMP']).resolve(strict=True)/'tl11-disk-test'
    try:
        if sys.argv[1]=='test':
            sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tl13'/'return'))
            import persistent
            persistent.rehearse(root, sys.modules[__name__])
        else:
            {'stage':stage}[sys.argv[1]](root)
    except Exception:
        record(status='incomplete')
        raise
