"""Generate D source or recover an offline descriptor. Never runs DTrace."""
import hashlib, sys
from pathlib import Path
gold='f10d3395fce4e4b7ee3718623f52df1ff7176634f5f918ff5abfd7c55172f599'


def extract(lines):
    chunks={}
    for line in lines:
        if not line.startswith('DESC '):continue
        _,off,h=line.split()
        i=int(off)
        if i not in range(0,686,16) or i in chunks or len(h)!=2*min(16,686-i):
            raise ValueError('bad chunk '+off)
        chunks[i]=bytes.fromhex(h)
    if len(chunks)!=43:raise ValueError('incomplete descriptor')
    return b''.join(chunks[i] for i in sorted(chunks))


def dump(i,n):
    return ', '.join('*((uint8_t *)arg0 + %d)'%j for j in range(i,i+n))


def generate(fbt):
    print('#pragma D option quiet\n#pragma D option bufsize=4m')
    print('BEGIN { got = 0; rows = 0; frames = 0; }')
    for i in range(0,686,16):
        n=min(16,686-i)
        end='got = 1;' if i+n==686 else ''
        print(f'sdt:tp_iichid::chuwi-descriptor /arg1 == 686 && got == 0/ '
              f'{{ printf("DESC {i} {"%02x"*n}\\n", {dump(i,n)}); {end} }}')
    print('sdt:tp_iichid::chuwi-wire /arg1 == 32 && frames < 2048/ '
          '{ frames++; printf("WIRE %d '+'%02x'*32+'\\n", arg2, '+dump(0,32)+'); }')
    for event,args in dict(read='arg0,arg1,arg2,arg3,arg4',other='arg0',
            input='arg0,arg1,arg2,arg3,arg4',queue='arg0 != 0,arg1,arg2',
            send='arg2,(int32_t)arg3',sent='arg0',drop='arg0,arg1',
            stop='arg0,arg1',drained='arg0,arg1,arg2,arg3').items():
        fmt=' %d'*(args.count(',')+1)
        print(f'sdt:tp_iichid::chuwi-{event} /rows < 16384/ '
              f'{{ rows++; printf("{event} %d{fmt}\\n", timestamp,{args}); }}')
    if fbt:
        print("""sdt:tp_iichid::chuwi-send { self->msg = arg1; }
fbt:consms:consmslrput:entry /self->msg && self->msg == arg1/
{ self->lower = 1; @lower = count(); }
fbt::putnext:entry /self->lower && self->msg == arg1/ { @forward = count(); }
fbt:consms:consmslrput:return /self->lower/ { self->lower = 0; }
sdt:tp_iichid::chuwi-sent { self->msg = 0; self->lower = 0; }
END { printa("lower %@d\\n", @lower); printa("forward %@d\\n", @forward); }""")
    print('tick-20s { exit(0); }')


if __name__=='__main__':
    if sys.argv[1:] in (['script'],['script','fbt']):
        generate(len(sys.argv)==3)
    elif len(sys.argv)==4 and sys.argv[1]=='extract':
        b=extract(Path(sys.argv[2]).read_text().splitlines())
        h=hashlib.sha256(b).hexdigest()
        with open(sys.argv[3],'xb') as f:f.write(b)
        print(h,'MATCH' if h==gold else 'DIFFERENT')
    else:raise SystemExit('script [fbt] | extract trace.txt new.bin')
