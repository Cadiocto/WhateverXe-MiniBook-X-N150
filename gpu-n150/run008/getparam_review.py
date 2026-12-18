"""Static GETPARAM evidence. Command bytes are not in the relocation dump."""
from pathlib import Path
import json
import re
import sys
import desktop
import media_abi
from desktop import require


def position(symbols,sections,relocs):
    tables=re.findall(r'^\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+OBJECT\s+LOCAL\s+DEFAULT\s+'
                      r'(\d+)\s+i915_ioctls$',symbols,re.M)
    handlers=re.findall(r'^\s*\d+:\s+[0-9a-f]+\s+([1-9]\d*)\s+FUNC\s+GLOBAL\s+DEFAULT\s+'
                        r'\d+\s+i915_getparam_ioctl$',symbols,re.M)
    sites=re.findall(r'^\s*R_AMD64_64\s+(0x[0-9a-f]+)\s+0\s+\.rela\.rodata\s+'
                     r'i915_getparam_ioctl$',relocs,re.M)
    require(len(tables)==len(handlers)==len(sites)==1,'GETPARAM evidence')
    start,size,section=tables[0]
    require(re.search(r'^Section Header\['+section+r'\]:\s+sh_name: \.rodata$',
                      sections,re.M),'table section')
    offset=int(sites[0],16)-int(start,16)
    # LP64 drm_ioctl_desc { u32 cmd, enum flags, func *, name * }.
    # GETPARAM is seventh in i915_driver.c, not a generic indexing rule.
    require(int(size)==59*24 and offset==6*24+8,'table position')
    return dict(start=hex(int(start,16)),size=int(size),relocation=sites[0],
                offset=offset,slot=6,handler_bytes=int(handlers[0]))


def model(caller,entry):
    require({caller,entry}<={0x80106446,0xc0106446},'LP64 GETPARAM variants')
    shared=caller & entry
    return dict(user=hex(caller),entry_hypothesis=hex(entry),
                match='exact' if caller==entry else 'group+number',
                struct_in=16 if shared & 0x80000000 else 0,
                struct_out=16 if shared & 0x40000000 else 0)


def audit(native,prior):
    _,log=desktop.read(native,'uapi')
    values=media_abi.getparam(log)
    variants=[int(values[key],16) for key in ('gfx','iowr')]
    modules={name:position((prior/(name+'-readelf-symbols.txt')).read_text(),
                           (prior/name/'elfdump-c.txt').read_text(),
                           (prior/name/'elfdump-r.txt').read_text())
             for name in ('headless','display')}
    return dict(modules=modules,lp64=values,
                model=[model(c,k) for c in variants for k in variants],
                nested_copyout='NOT TESTED',device='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
