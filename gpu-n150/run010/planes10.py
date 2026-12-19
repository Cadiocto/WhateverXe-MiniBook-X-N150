"""One BO, linear 4:2:0, same stride, no crop. No mappings of actual video."""
from dataclasses import dataclass
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run009'))
from video9 import Pipeline,Surface,need


@dataclass(frozen=True)
class Plane:
    index:int
    offset:int
    pitch:int
    modifier:str='LINEAR'


def inspect(layout,planes,blob):
    need(type(layout) is Surface and type(planes) is tuple and len(planes)==2 and
         type(blob) is bytes,'immutable import')
    layout.checked(len(blob))
    for p,start in zip(planes,(0,layout.uv)):
        need(type(p) is Plane and all(type(k) is int for k in (p.index,p.offset,p.pitch))
             and type(p.modifier) is str and p==Plane(0,start,layout.stride),'plane descriptor')
    step=2 if layout.format=='P010' else 1
    result=[]
    for p,rows in zip(planes,(layout.height,layout.height//2)):
        for y in range(rows):
            pos=p.offset+y*p.pitch
            row=blob[pos:pos+step*layout.width]
            if step==2:
                need(not any(x&63 for x in row[::2]),'nonzero P010 low bits')
                row=tuple((a|b<<8)>>6 for a,b in zip(row[::2],row[1::2]))
            result.append(tuple(row))
    return tuple(result)


def show(pipe,token,consumer,domain,layout,planes,blob,reference):
    """Compare with independent active Y and UV rows before handing off."""
    need(type(pipe) is Pipeline,'pipeline')
    f=pipe._frame(token,'ready')
    need(type(blob) is bytes and len(blob)==f.span.length,'one bounded object')
    need(type(reference) is tuple and all(type(row) is tuple and
         all(type(x) is int for x in row) for row in reference),'sample representation')
    need(inspect(layout,planes,blob)==reference,'reference mismatch')
    pipe.present(token,consumer,domain,layout)
