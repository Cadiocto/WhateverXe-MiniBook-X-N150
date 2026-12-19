"""X03 + one unprivileged probe, preserving every original assertion."""
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent


def generate(dst):
    data=(HERE.parent/'run010/client10.c').read_text()
    for before,after in [
        ('static void render(Window root)', '#include "probe11.h"\nstatic void render(Window root)'),
        ('    render(root);','    if (!diagnostic) present11(root);\n    render(root);'),
        ('    puts("XGetImage magenta PASS");','    pixels11(dbl);\n    puts("XGetImage magenta PASS");')]:
        if data.count(before)!=1:raise ValueError('client insertion')
        data=data.replace(before,after)
    dst.write_text(data)


def pixels():
    palette=['ff0000','00ff00','0000ff','ffff00','00ffff']
    for n in range(2):
        for i,(x,y) in enumerate(((0,0),(31,0),(0,31),(31,31),(16,16))):
            c=palette[(i+n)%5]
            yield f'PIXEL {n} {x} {y} {31-y} {c} {c}'


def verify(text):
    if (text.count('FOCUS RESIZE EXPOSE XTEST-POINTER PASS')!=1 or
            not re.search(r'^PRESENT version=1\.\d+$',text,re.M)):
        raise ValueError('interaction')
    if list(pixels())!=[l for l in text.splitlines() if l.startswith('PIXEL ')]:
        raise ValueError('GL or X11 corners, centre or frame')
    return dict(**events(text),pixels=10)


def events(text):
    if not re.search(r'^PRESENT version=1\.\d+$',text,re.M):
        raise ValueError('Present missing')
    events=[l.split() for l in text.splitlines() if l.partition(' ')[0] in
            ('SUBMIT','COMPLETE','IDLE','RELEASE')]
    if len(events)!=32:raise ValueError('event count')
    pix={}
    clock=[]
    for i in range(8):
        submit,a,b,release=events[4*i:4*i+4]
        p=submit[-1]
        pair=[str(i+1),p]
        if (submit!=['SUBMIT']+pair or not p.isdecimal() or int(p)<=0 or
                pix.setdefault(i%2,p)!=p or
                release!=['RELEASE']+pair+[f'{(i+1)*0x010509:06x}']):
            raise ValueError('lifetime or pixmap content')
        if a[0]=='IDLE':a,b=b,a
        if (b!=['IDLE']+pair or a[:3]!=['COMPLETE']+pair or len(a)!=5 or
                not all(t.isdecimal() for t in a[3:])):
            raise ValueError('Present completion')
        clock.append(list(map(int,a[3:])))
    if len(set(pix.values()))!=2 or any(x>y for a,b in zip(clock,clock[1:]) for x,y in zip(a,b)):
        raise ValueError('pool or event clock')
    return dict(frames=8,pixmaps=2,ust_msc=clock)


def raster(text):
    saved=verify(text)
    for tag,expected in [('FULL_RASTER',[f'FULL_RASTER {n} pixels=1024 differences=0' for n in range(2)]),
                         ('GL_STATUS',[f'GL_STATUS {n} draw=0 read=0' for n in range(2)])]:
        if [s for s in text.splitlines() if s.startswith(tag+' ')]!=expected:
            raise ValueError('incomplete raster '+tag)
    raw=[s.split() for s in text.splitlines() if s.startswith('SCISSOR ')]
    if len(raw)!=20:raise ValueError('missing scissor observations')
    failures=[]
    for mode in range(2):
        bad=0
        for line,row in zip(pixels(),raw[10*mode:10*mode+10]):
            _,n,x,y,gy,c,_=line.split()
            if (row[:6]!=['SCISSOR',str(mode),n,x,gy,c] or len(row)!=8 or
                    not re.fullmatch('[a-f0-9]{6}',row[6]) or not row[7].isdecimal()):
                raise ValueError('scissor observation')
            bad+=row[6]!=c or row[7]!='0'
        failures.append(bad)
    if [l for l in text.splitlines() if l.startswith('SCISSOR_RESULT ')]!=[
            f'SCISSOR_RESULT {i} {v}' for i,v in enumerate(failures)]:
        raise ValueError('scissor diagnostic')
    return dict(**saved,raster=2048,scissor_mismatch=failures)
