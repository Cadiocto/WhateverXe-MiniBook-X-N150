"""Finite model of panel recognition and cancellation. No transport or hardware API."""
from dataclasses import dataclass
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run010'))
from dsi10 import Chain,parse,sections,require
from lease10 import Lease
from display9 import CHECKS
from vbt import Cursor,sequences

# Deliberately narrow test profile for video mode. No DCS/GPIO transactions.
# IDs follow intel_dsi_vbt_defs.h at 8d3ae592. BDB enumeration is NOT execution order.
UP=(10,1,2,3,6)
DOWN=(7,4,5,11)


@dataclass(frozen=True)
class Delay:
    code:int
    offset:int
    extent:int
    waits_us:tuple


def recognize(vbt,compare=None):
    route=parse(vbt,compare)
    block=sections(vbt)[1][53]
    inventory=sequences(block)[route.slot]
    require(tuple(k for k,_ in inventory)==tuple(sorted(UP+DOWN)),'incomplete video sequence set')
    rows={}
    buf=Cursor(block[5:])
    while buf.left():
        slot=buf.number(1)
        n=buf.number(4)
        start=buf.pos+5
        group=Cursor(buf.take(n))
        if slot!=route.slot:continue
        while True:
            offset=start+group.pos
            code=group.number(1)
            if code==0:break
            extent=group.number(4)
            seq=Cursor(group.take(extent))
            waits=[]
            while True:
                typ=seq.number(1)
                if typ==0:break
                require(typ==2 and seq.number(1)==4,'only synthetic delay metadata')
                waits.append(seq.number(4))
            require(not seq.left() and waits and all(0<t<=5000000 for t in waits),'incomplete wait')
            rows[code]=Delay(code,offset,5+extent,tuple(waits))
        require(not group.left(),'panel extent')
    plan=tuple(rows[i] for i in UP+DOWN)
    require(sum(sum(row.waits_us) for row in plan)==route.panel.profile.pauses_us,'delay accounting')
    return route,plan


@dataclass(frozen=True,eq=False)
class Request:
    stage:str
    value:object
    identity:str
    parent:object


class Adapter:
    """Track readback and reserve any in-flight observation until fresh reversal."""
    def __init__(self,vbt,compare=None):
        route,self.plan=recognize(vbt,compare)
        self.chain=Chain(route)
        self.current=None
        self.lease=None
        self.closed=False
        self.trace=[]

    def _issue(self,stage,value,parent):
        require(not self.closed and self.current is None,'cancelled or outstanding')
        self.current=Request(stage,value,self.chain.route.identity,parent)
        return self.current

    def discover(self):
        require(not self.closed and self.lease is None and self.current is None,'discovery phase')
        item=self.chain.request()
        return self._issue(item.stage,item,self.chain.ticket)

    def bind(self,hand,console,regions,owner,observed):
        require(not self.closed and self.current is None and self.lease is None and
                self.chain.state=='matched in memory','graph not negotiated')
        self.lease=Lease(self.chain,hand,console,regions,owner,observed=observed)
        return self.lease

    def observe(self):
        l=self.lease
        require(not self.closed and l is not None and l.hand.state=='checking','binding phase')
        stage=CHECKS[len(l.hand.checked)]
        value={'firmware_readout':l.hand.journal.original,'surface_latched':l.snapshot,
               'first_frame':l.snapshot,'brightness_readback':l.snapshot}.get(stage,True)
        return self._issue(stage,value,l.ticket)

    def brightness(self,level):
        l=self.lease
        require(not self.closed and self.current is None and l is not None and l.owner=='model' and len(self.trace)==len(UP),
                'no simulated brightness owner')
        j=l.hand.journal
        return self._issue('pwm',(j.original.period,j.request(l.ticket,level)),l.ticket)

    def commit_delay(self,code):
        require(self.current is None and self.lease is not None and self.lease.owner=='model'
                and type(code) is int and len(self.trace)<len(self.plan),'sequence phase')
        row=self.plan[len(self.trace)]
        require(code==row.code,'sequence order')
        return self._issue('delay',row,self.lease.ticket)

    def reply(self,request,observed):
        require(not self.closed and request is self.current and type(request) is Request,'late reply')
        step=request.stage
        if step=='pwm':
            valid=(type(observed) is tuple and len(observed)==2 and
                   all(type(v) is int for v in observed) and observed==request.value)
        else:
            valid=observed is request.value
        l=self.lease
        if l is not None:
            valid=(valid and l.hand.ticket is request.parent is l.ticket and
                   l.hand.pipe.device is l.device and not l.device.quarantined and
                   l.generation==l.device.generation and (l.device.aperture,l.device.reserved)==l.original)
        if not valid:
            self.cancel()
            raise ValueError('readback conflict')
        self.current=None
        if l is None:
            self.chain.receive(observed)
        elif step=='pwm':
            l.hand.journal.observed(l.ticket,*observed)
        elif step=='delay':
            self.trace.append(observed)
        else:
            l.adopt(step,observed)

    def cancel(self):
        require(not self.closed,'already cancelled')
        self.closed=True
        pending,self.current=self.current,None
        if self.lease is None:
            self.chain.cancel(self.chain.ticket)
            return
        l=self.lease
        if pending and pending.stage in CHECKS:
            # Even a partially completed latch needs a proof of reversal.
            try:l.adopt(pending.stage,False)
            except ValueError:pass
        if l.owner!='retained':l.stop()

    def reverse(self):
        require(self.closed and self.lease is None and self.chain.state=='held' and
                self.current is None,'graph held')
        self.current=Request('undo',self.chain.pending[-1],self.chain.route.identity,self.chain.ticket)
        return self.current

    def reversed(self,request,stopped):
        require(self.closed and self.lease is None and self.current is request and
                type(request) is Request and request.stage=='undo','old reversal')
        self.current=None
        self.chain.undo(request.parent,request.value,stopped)
