"""One validated VBT view shared by the R7/R8 parser and a C LFP comparator."""
from pathlib import Path
import ctypes as ct
from dataclasses import dataclass,field
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run008'))
import panel
from vbt import inventory,sections,require


def decoder(library):
    compare=ct.CDLL(str(library)).oi_lfp9
    compare.argtypes=[ct.c_char_p,ct.c_size_t]*2+[ct.c_size_t,ct.c_char_p,ct.c_size_t,ct.c_uint]
    compare.restype=ct.c_int
    return compare


@dataclass(frozen=True)
class Description:
    profile:panel.Profile
    timing:str
    controller:int
    source:str
    actual_panel:str=field(default='UNKNOWN',init=False)
    permitted:bool=field(default=False,init=False)


def reconcile(blob,compare):
    record=inventory(blob)
    version,b=sections(blob)
    slot=record.selected
    if {41,42}.intersection(b):
        require({41,42}<=b.keys(),'incomplete LFP pair')
        # sections() has checked all extents. Iterate in wire order, taking
        # actual v3 payload length, not the unused 16-bit count at offset 1.
        start=struct.unpack_from('<I',blob,28)[0]
        offset=panel.u16(blob,start+18)
        for key,payload in b.items():
            offset+=3
            if key==42:
                break
            offset+=len(payload)
        require(blob[start+offset:start+offset+len(b[42])]==b[42],'BDB payload')
        code=compare(bytes(b[41]),len(b[41]),bytes(b[42]),len(b[42]),offset,
                     bytes(b[58]),len(b[58]),slot)
        require(code==0,'LFP refusal '+str(code))
        timing='GDTD + LFP'
    else:
        timing='GDTD only'
    # Keep every R8 acceptance predicate, including its legacy-table veto
    # on the old public entry point.
    profile=panel._profile(record,version,b)
    method=b[43][113+slot]
    require(method==2,'unknown source')
    return Description(profile,timing,method>>4,'DISPLAY_DDI PWM candidate')
