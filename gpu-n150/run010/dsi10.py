"""Conservative one-panel evidence model, no register or bus access."""
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run009'))
from panel9 import reconcile, sections, require, Description
from panel import u16


@dataclass(frozen=True)
class Route:
    version: int
    stride: int
    slot: int
    identity: str
    panel: Description
    link: tuple
    pulse: tuple
    port: str = field(default='A',init=False)
    permitted: bool = field(default=False,init=False)


def parse(blob,compare):
    v,b=sections(blob)
    require(236<=v<=256 and {2,40,43,52,53,58}<=b.keys(),'BDB subset')
    stride=40 if v==256 else 39
    head=b[2]
    require(len(head)>=5+stride and head[4]==stride and (len(head)-5)%stride==0,'child size for BDB')
    # This profile cannot resolve LFP2, multiple DSI ports or a bridge.
    live=[]
    for i in range(5,len(head),stride):
        row=head[i:i+stride]
        if not any(row):
            continue
        handle,kind=unpack_from('<HH',row)
        require(handle and kind,'incomplete child')
        if handle in (8,128) or kind&0x400 or 21<=row[16]<=24:
            require((handle,kind,row[16])==(8,0x1400,21),'non-unique LFP1 MIPI A')
            require(not (row[10]&14 or row[24]&7 or row[29] or row[33]&3),'bridge or conflicting link')
            live.append(i)
    require(len(live)==1,'DSI child count')
    # 0xff is PnP, not evidence that there is no second panel. The child
    # loop above independently rejects LFP2. Only explicit LFP1 is resolved.
    options=b[40]
    require(len(options) in (2,30 if v<240 else 34),'LFP selector extent')
    require(options[1]==255 and not any(options[26:]),'secondary or placement unresolved')
    require(not {41,42}.intersection(b) or callable(compare),'LFP comparison required')
    slot=b[40][0]
    require(slot<6,'slot')
    lamp=b[43]
    require(len(lamp)==(273 if v<239 else 305),'backlight extent')
    require(lamp[113+slot]==2 and lamp[257+slot]==8,'DDI PWM controller 0, 8 bit only')
    require(all(u16(lamp,k+4*slot)==0 for k in (131,195)),'brightness reserved')
    desc=reconcile(blob,compare)
    cfg=b[52][122*slot:122*(slot+1)]
    flags=unpack_from('<I',cfg,2)[0]
    require(not flags&0xfffe0002 and not u16(cfg,8)&0xfffe and cfg[10]==0,'MIPI reserved bits')
    require(flags&0x200 and not flags&0x100,'SOC PWM only, no CABC')
    require(desc.profile.index==slot and desc.profile.lanes==4,'selected link')
    # Carry every timing byte. Equal frame rate or pixel count is insufficient.
    timing=bytes(b[58][2+28*slot:30+28*slot])
    link=(desc.profile.lanes, 'RGB888', 'sync-events', timing)
    pwm=desc.profile.pwm
    pulse=('SOC','DISPLAY_DDI',desc.controller,pwm.frequency,pwm.minimum,pwm.initial,pwm.low)
    return Route(v,stride,slot,sha256(blob).hexdigest(),desc,link,pulse)


@dataclass(frozen=True)
class Reply:
    ticket: object
    stage: str
    upstream: object
    port: str
    slot: int
    link: tuple
    pulse: tuple
    identity: str


class Chain:
    """One graph of matching observations. No device activation or emulated sleeps."""
    order=('host','encoder','connector')

    def __init__(self,route):
        require(type(route) is Route and not route.permitted,'inventory')
        self.route=route
        self.ticket=object()
        self.pending=[]
        self.state='checking'
        self.parent=self.ticket
        self.outstanding=None
        self.holder=None

    def request(self):
        require(self.state=='checking' and self.outstanding is None,'closed graph or request pending')
        r=self.route
        stage=self.order[len(self.pending)]
        self.outstanding=Reply(self.ticket,stage,self.parent,r.port,r.slot,r.link,r.pulse,r.identity)
        # A request already handed out must be accounted for even if cancelled
        # before the first reply. Do not count it twice on timeout.
        self.pending.append(stage)
        return self.outstanding

    def receive(self,reply):
        require(self.state=='checking' and self.outstanding is not None,'unsolicited reply')
        target=self.outstanding
        self.outstanding=None
        if not (type(reply) is Reply and reply.ticket is target.ticket
                and reply.upstream is target.upstream and type(reply.slot) is int
                and all(type(v) is str for v in (reply.stage,reply.port,reply.identity))
                and type(reply.link) is tuple and type(reply.pulse) is tuple
                and tuple(map(type,reply.link))==tuple(map(type,target.link))
                and tuple(map(type,reply.pulse))==tuple(map(type,target.pulse)) and reply==target):
            self.state='held'
            raise ValueError('conflicting or missing '+target.stage)
        self.parent=object()
        if len(self.pending)==len(self.order):
            self.state='matched in memory'

    def cancel(self,ticket,*,holder=None):
        require(ticket is self.ticket and holder is self.holder and
                self.state in ('checking','matched in memory'),'cancel')
        self.outstanding=None
        self.state='held' if self.pending else 'released'

    def undo(self,ticket,stage,stopped,*,holder=None):
        require(ticket is self.ticket and holder is self.holder and type(stage) is str and
                self.state=='held' and self.pending and
                self.pending[-1]==stage and stopped is True,'retain chain')
        self.pending.pop()
        if not self.pending:
            self.state='released'
