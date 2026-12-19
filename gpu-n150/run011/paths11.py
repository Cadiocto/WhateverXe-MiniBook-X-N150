"""Relocate only fixed-width, non-executable path strings on private ELF copies."""
import hashlib,mmap,struct
from profiles11 import c,TARGET,require

OLD=bytes(c.ROOT/'prefix')
NEW=bytes(TARGET)


def locations(raw,prefix,selected=None):
    require(len(OLD)==len(NEW)>1 and raw[:6]==b'\x7fELF\x02\x01' and
            raw[18:20]==b'\x3e\x00' and len(raw)>=64,'path file')
    off,=struct.unpack_from('<Q',raw,40)
    step,count,si=struct.unpack_from('<HHH',raw,58)
    require(step==64 and 0<si<count and off+step*count<=len(raw),'section headers')
    def section(i):
        return struct.unpack_from('<IIQQQQ',raw,off+step*i)
    strings=section(si)
    start,limit=strings[4],strings[4]+strings[5]
    require(strings[1]==3 and limit<=len(raw),'section names')
    hits=[]
    for i in range(count):
        k,kind,flags,addr,a,length=section(i)
        if not flags&2 or kind==8:continue
        end=a+length
        require(end<=len(raw) and start+k<limit,'section extent')
        pos=raw.find(prefix,a,end)
        while pos!=-1:
            if selected is not None and pos not in selected:
                pos=raw.find(prefix,pos+len(prefix),end)
                continue
            stop=raw.find(b'\0',start+k,limit)
            name=raw[start+k:stop]
            require(stop>=0 and not flags&5 and
                    (name,kind) in [(b'.rodata',1),(b'.dynstr',3)] and
                    raw[pos-1:pos] in (b'\0',b',',b':') and
                    raw[pos+len(prefix):pos+len(prefix)+1]==b'/','non-path or executable')
            hits.append([pos,name.decode()])
            pos=raw.find(prefix,pos+len(prefix),end)
    require(len(hits)==len({row[0] for row in hits}),'duplicate offset')
    return sorted(hits)


def apply(path):
    # Caller passes a new regular staging copy, never the build or the VM binary.
    with path.open('r+b') as f,mmap.mmap(f.fileno(),0) as raw:
        before=hashlib.sha256(raw).hexdigest()
        hits=locations(raw,OLD)
        for pos,_ in hits:raw[pos:pos+len(NEW)]=NEW
        raw.flush()
        return dict(before=before,changes=hits)


def verify(raw,row):
    require(not locations(raw,OLD),'build prefix')
    allowed=locations(raw,NEW,{hit[0] for hit in row['changes']})
    digest=hashlib.sha256()
    start=0
    for hit in row['changes']:
        pos=hit[0]
        require(hit in allowed and start<=pos,'offset')
        digest.update(memoryview(raw)[start:pos])
        digest.update(OLD)
        start=pos+len(NEW)
    digest.update(memoryview(raw)[start:])
    require(digest.hexdigest()==row['before'],'unexpected byte change')
