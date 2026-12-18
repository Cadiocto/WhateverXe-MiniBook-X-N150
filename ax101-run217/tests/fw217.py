"""Decode the supplied firmware TLVs, never send commands to a radio."""
import struct,hashlib,sys
from pathlib import Path
data=Path(sys.argv[1]).read_bytes()
sha=hashlib.sha256(data).hexdigest()
assert sha=='bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8'
assert struct.unpack_from('<I',data,72)[0]==77
p=88
commands={}
caps={}
api={}
while p<len(data):
    t,n=struct.unpack_from('<II',data,p)
    v=data[p+8:p+8+n]
    assert len(v)==n
    if t==48:
        for cmd,group,version,notification in struct.iter_unpack('4B',v):
            commands[group,cmd]=version
    if t in (29,30):
        idx,bits=struct.unpack('<II',v)
        (caps if t==30 else api)[idx]=bits
    if t==31:
        channels=struct.unpack('<I',v)[0]
    p+=8+((n+3)&~3)
assert p==len(data) and commands[1,13]==15 and commands[1,14]==1
assert caps[0] & (1<<2) and channels==67
print('API 77', sha, 'UMAC=1 SCAN_REQ=15 SCAN_ABORT=1 channel_capacity=67')
print('fragmented capability',bool(api[0]&256),'extended channel version',bool(api[1]&1<<26))
assert commands[5,0x17]==3 and commands[1,0x19]==2
print('SCD_QUEUE_CONFIG=3 REMOVE_STA=2')
