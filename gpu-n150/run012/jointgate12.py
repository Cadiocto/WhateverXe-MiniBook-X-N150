"""Independent acceptance of the private, software-only desktop and input seat."""
import re


def present_fields(text):
    """Check X Present wire widths before RUN011 checks ordering and pixels."""
    version=[]
    kinds={'SUBMIT':3,'COMPLETE':5,'IDLE':3,'RELEASE':4}
    count=0
    for line in text.splitlines():
        fields=line.split()
        if not fields:continue
        kind=fields[0]
        if kind=='PRESENT':
            version.append(line)
            continue
        if kind not in kinds:continue
        if len(fields)!=kinds[kind] or ' '.join(fields)!=line:return False
        for index,bits in enumerate((32,32,64,64) if kind=='COMPLETE' else (32,32),1):
            word=fields[index]
            if not re.fullmatch(r'0|[1-9][0-9]{0,19}',word) or int(word)>=1<<bits:return False
            if index==2 and word=='0':return False
        count+=1
    return (count==32 and len(version)==1 and
            re.fullmatch(r'PRESENT version=1\.(0|[1-9][0-9]{0,9})',version[0]) is not None and
            int(version[0].split('.')[-1])<1<<32)


def thread_errno(imports):
    symbols={s.split()[-1].split('@')[0] for s in imports.splitlines() if s.split()}
    return '___errno' in symbols and 'errno' not in symbols


def sequence(text):
    rows=text.splitlines()
    if not rows:return False
    m=re.fullmatch(r'XI 2\.\d+ pad=(\d+) usb=(\d+)',rows[0])
    if not m or int(m[1])<=0 or int(m[2])<=0 or m[1]==m[2]:return False
    pad,usb=m.groups()
    edges=[(pad,b) for b in (1,-1,1,-1,3,-3,1)]+[(usb,3),(usb,-3)]
    edges.extend((pad,b) for b in (-1,5,-5,4,-4,3,-3))
    return ([v for v in rows if v.startswith('XI2 ')]==[f'XI2 {n} {b}' for n,b in edges]
            and [v for v in rows if v.startswith('CORE ')]==[f'CORE {b}' for _,b in edges]
            and [v.split()[-1] for v in rows if v.startswith('POINTER ')]==
                ['held=0','held=0','held=1','held=1']
            and rows[-1]=='VUID XI2 double right drag wheel peer ENODEV PASS')


def lifetime(text):
    active=set()
    order=[]
    count=0
    for line in text.splitlines():
        if line.startswith('L12 '):
            event,*ids=line.split()[1:]
            if event in ('attach','detach'):
                if len(ids)!=2 or not all(i.isdecimal() for i in ids):return False
                pair=tuple(ids)
                if event=='attach':
                    if pair in active:return False
                    active.add(pair)
                    count+=1
                elif pair not in active:return False
                else:active.remove(pair)
            else:order.append(event)
        elif line.startswith('DT12 put '):order.append('put')
        elif line in ('REBIND cyan PASS','CLOSE PASS'):order.append(line)
    return (count>0 and not active and order==['unbind','put','returned']*2+
            ['REBIND cyan PASS','destroy','CLOSE PASS'])


def verdict(r):
    desktop=r['desktop']
    results=r['mesa']
    return dict(mate=(len(desktop)==2 and r['ddx']=='PASS' and all(
        d['result']=='PASS' and len(d['loaded'])==4 and all(d['loaded'].values())
        and isinstance(d['present'],dict) and d['present']['frames']==8 for d in desktop)),
        glx=(len(results)==4 and [(t['session'],t['mode']) for t in results]==
            [(i,mode) for i in (1,2) for mode in ('reference','candidate')] and
            all(t['result']=='PASS' and t['frames']==8 and t['raster']==2048 and
                t['scissor_mismatch']==([10,0] if t['mode']=='reference' else [0,0]) for t in results)),
        xi2=(r.get('xi2')==dict(result='PASS',replay=True,loaded=True,client=0)))
