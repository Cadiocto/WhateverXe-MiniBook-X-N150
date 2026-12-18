"""Structural subset for generated VBT fixtures. No transport, timing or device backend."""
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from struct import unpack_from
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run007'))
from vbt import inventory, sections, Cursor, require


@dataclass(frozen=True)
class PWM:
    frequency: int
    minimum: int
    initial: int
    low: bool

    def scale(self,level,period):
        require(type(period) is int and 0<period<0xffffffff and
                type(level) is int and 0<=level<=65535,'PWM range')
        # Logical duty only. Preserve polarity metadata. Zero is distinct from off.
        return 0 if not level else max((level*period+32767)//65535,
                                       (self.minimum*period+127)//255)


@dataclass(frozen=True)
class Profile:
    index: int
    mounting: int
    active: tuple
    hz: Fraction
    lanes: int
    pwm: PWM
    pps_us: tuple
    pauses_us: int
    permitted: bool = field(default=False,init=False)


def u16(b,i):
    return unpack_from('<H',b,i)[0]


def endpoint(data):
    require(len(data)>=5 and 33<=data[4]<=64,'child stride')
    size = data[4]
    require((len(data)-5)%size==0,'child extent')
    rows = [(u16(data,i+2),data[i+16]) for i in range(5,len(data),size)]
    require([x for x in rows if x[0]&0x400]==[(0x1400,21)],'one DSI A child')
    require(sum(port==21 for _,port in rows)==1,'ambiguous port')


def backlight(data,i):
    require(len(data)>=273 and data[0]==6,'backlight layout')
    flags=data[1+6*i]
    require(flags&3==2 and data[113+i]==2 and data[257+i]==8,'unsupported backlight')
    pwm=PWM(u16(data,2+6*i),u16(data,193+4*i),u16(data,129+4*i),bool(flags&4))
    # Never clip unknown profiles into the admitted subset.
    require(pwm.frequency and pwm.minimum<=64 and pwm.minimum<=pwm.initial<=255,'PWM limits')
    return pwm


def pauses(data,selected):
    # RUN007 already validated all v3 extents and terminators. This subset
    # accepts only declarative waits. Never interpret a packet or invoke a timer.
    src=Cursor(data[5:])
    total=0
    while src.left():
        i=src.number(1)
        group=Cursor(src.take(src.number(4)))
        while group.number(1):
            ops=Cursor(group.take(group.number(4)))
            while True:
                typ=ops.number(1)
                if not typ:
                    break
                require(typ==2 and ops.number(1)==4,'unmodelled panel operation')
                n=ops.number(4)
                if i==selected:
                    total+=n
                    require(total<=5000000,'wait budget')
    return total


def describe(blob):
    rec=inventory(blob)
    version,b=sections(blob)
    require(not {41,42}.intersection(b),'legacy LFP reconciliation required')
    return _profile(rec,version,b)


def _profile(rec,version,b):
    require(236<=version<=256 and {2,43}<=b.keys(),'unqualified profile')
    endpoint(b[2])
    i=rec.selected
    pwm=backlight(b[43],i)
    cfg=b[52][122*i:122*(i+1)]
    flags=unpack_from('<I',cfg,2)[0]
    require(not flags&4 and (flags>>3)&3==2 and not rec.link.cmd_mode and
            rec.link.transfer_mode==2 and rec.link.color_format==4 and
            u16(cfg,6)==12 and cfg[23]==0 and u16(cfg,24)&7==0,'unsupported MIPI link')
    require(u16(cfg,98)>=cfg[94] and u16(cfg,105)>=cfg[104],'PHY bounds')
    dt=b[58][2+28*i:]
    # Match the paired Mode.valid() bounds, including equality at 65536.
    require(u16(dt,4)+u16(dt,6)<=65536 and
            u16(dt,12)+u16(dt,14)<=65536,'GDTD total extent')
    require(u16(dt,8)+u16(dt,10)<u16(dt,6) and
            u16(dt,16)+u16(dt,18)<u16(dt,14),'blanking margin')
    require(rec.active==(1200,1920),'unexpected physical raster')
    pps=tuple(t*100 for t in rec.link.delays_100us)
    require(max(pps)<=5000000,'PPS budget')
    return Profile(i,rec.link.rotation_code,rec.active,rec.refresh,rec.link.lanes,
                   pwm,pps,pauses(b[53],i))


def physical(x,y,owners):
    # The owner list records one logical -> physical transform.
    require(owners in (('rotfb',),('composition',),('plane',)),'rotation owner')
    require(type(x) is int and type(y) is int and 0<=x<1920 and 0<=y<1200,'logical point')
    return 1199-y,x
