"""Small, read-only VBT inventory for synthetic fixtures. No transport backend."""
from dataclasses import dataclass
from fractions import Fraction
import struct


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class Cursor:
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def left(self):
        return len(self.data)-self.pos

    def take(self, n):
        require(0 <= n <= self.left(), 'truncated record')
        self.pos += n
        return self.data[self.pos-n:self.pos]

    def number(self, n):
        return int.from_bytes(self.take(n),'little')


@dataclass(frozen=True)
class Link:
    config_id: int
    lanes: int
    dual_link: int
    cmd_mode: bool
    transfer_mode: int
    color_format: int
    rotation_code: int
    delays_100us: tuple


def configuration(data, panel):
    # Version 229+ subset, six packed slots followed by PPS, PWM and bus IDs.
    require(0<=panel<6 and len(data)==6*(122+10+4+1),'MIPI config size')
    key, bits, port = struct.unpack_from('<HIH',data,panel*122)
    color = (bits>>10)&15
    mode = (bits>>6)&3
    cmd = bool(bits&32)
    require(1<=color<=4 and (cmd or mode) and port&3!=3,'link description')
    pps = struct.unpack_from('<5H',data,6*122+panel*10)
    return Link(key,1+((port>>2)&3),port&3,cmd,mode,color,(bits>>14)&3,pps)


@dataclass(frozen=True)
class Inventory:
    version: int
    panels: tuple
    selected: int
    active: tuple
    refresh: Fraction
    blocks: tuple
    link: Link
    backlight_block: bool
    transport: str = 'UNKNOWN'
    permitted: bool = False


def sequences(data):
    src = Cursor(data)
    require(src.number(1)==3 and src.number(4)==len(data)-5,'sequence version/size')
    panels = {}
    while src.left():
        panel = src.number(1)
        require(panel < 6 and panel not in panels,'panel index')
        group = Cursor(src.take(src.number(4)))
        ops = {}
        while True:
            key = group.number(1)
            if not key:
                break
            require(key < 12 and key not in ops,'sequence ID')
            block = Cursor(group.take(group.number(4)))
            kinds = []
            while True:
                kind = block.number(1)
                if not kind:
                    break
                require(kind <= 6,'unknown element')
                length = block.number(1)
                require(length and (kind!=2 or length==4),'element size')
                block.take(length)  # Opaque. No packet decoding, writes or delays.
                kinds.append(kind)
            require(not block.left(),'element terminator')
            ops[key] = tuple(kinds)
        require(ops and not group.left(),'panel terminator')
        panels[panel] = tuple(sorted(ops.items()))
    return panels


def timings(data, panel):
    src = Cursor(data)
    size = src.number(2)
    require(size==28 and src.left()%size==0 and panel < src.left()//size <= 24,'GDTD table')
    src.take(panel*size)
    clock,w,hb,hf,hs,h,vb,vf,vs = struct.unpack_from('<I8H',src.take(size))
    require(clock and w and h and hs and vs and hf+hs<=hb and vf+vs<=vb,'GDTD timings')
    return (w,h), Fraction(clock*1000,(w+hb)*(h+vb))


def sections(blob):
    require(type(blob) is bytes and 48 <= len(blob) <= 65535,'immutable VBT bytes')
    require(blob[:4]==b'$VBT' and sum(blob)%256==0,'signature/checksum')
    hdr, total, start = struct.unpack_from('<HH2xI',blob,22)
    require(48<=hdr<=start<=total-22 and total==len(blob),'VBT extent')
    require(blob[start:start+16].rstrip(b'\0 ')==b'BIOS_DATA_BLOCK','BDB signature')
    version, header, size = struct.unpack_from('<3H',blob,start+16)
    require(version>=229 and 22<=header<=size and start+size==total,'BDB extent/version')
    src = Cursor(blob[start+header:])
    blocks = {}
    while src.left():
        key = src.number(1)
        length = src.number(2)
        require(key not in blocks,'duplicate BDB ID')
        if key==53:
            # In version 3 the embedded u32 overrides the legacy u16 size.
            look = Cursor(src.data[src.pos:])
            require(look.number(1)==3,'only sequence v3 supported')
            # Count panel groups only. Consume version and u32 exactly once.
            length = 5+look.number(4)
        require(length>0,'empty block')
        blocks[key] = src.take(length)
    return version,blocks


def inventory(blob):
    version,blocks = sections(blob)
    require({40,52,53,58} <= set(blocks),'missing required section')
    panel = blocks[40][0]
    table = sequences(blocks[53])
    require(panel in table,'no matching sequence')
    active, rate = timings(blocks[58],panel)
    return Inventory(version,tuple(sorted(table.items())),panel,active,rate,
                     tuple(sorted(blocks)),configuration(blocks[52],panel),43 in blocks)
