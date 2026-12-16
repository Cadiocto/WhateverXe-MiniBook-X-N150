import sys
from pathlib import Path
sys.path.insert(0,'diagnostics')
import collect as c
assert len(c.phases)==12 and sum(d for d,_ in c.phases)==77
r=c.syscall([(123,16),(123,17)])
assert r.index('BEGIN { n = 0; }')<r.index('n < 64000')
assert 'arg0 == 16' in r and 'arg0 == 17' in r
assert c.syscall([])==''
Path(sys.argv[1]).write_text(r)
d=Path('diagnostics')
t=(d/'transport.d').read_text()
assert t.count('%02x')==32
for s in (t,r,(d/'route.d').read_text()):
    assert r'\\n' not in s and 'tick-82s' in s and 'BEGIN {' in s
for name in ['tap','gesture','delta','suppress','pressure','drop','wire','read','input']:
    assert '::chuwi-'+name+' ' in t
b=bytearray(32)
b[0]=32;b[2]=1;b[28]=2;b[29]=1
b[3:8]=bytes([3,5,0,1,1])
b[23:28]=bytes([243,240,1,11,2])
def decode():return c.unpack('WIRE 99 10 '+b.hex())
rows=decode()
assert len(rows)==5 and [r[5:11] for r in rows if r[8]]==[(0,1,1,1,5,257),(15,1,1,1,496,523)]
b[0]=0
assert not decode()
print('PASS collector phases, D source, PID/FD filters, all 5 slots, id 0 and 15, stale tail')
routed=(d/'route.d').read_text()
assert all('::chuwi-'+k+' ' in routed for k in ('pulse','empty','send','sent'))
assert 'легко коснитесь' in c.phases[9][1] and 'тем же пальцем' in c.phases[4][1]
