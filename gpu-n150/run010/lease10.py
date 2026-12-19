"""Serialized handoff proof for a synthetic, already protected boot surface."""
from dataclasses import dataclass
from dsi10 import Chain,require
from display9 import Handover,RESTORE
from panel import physical
from safety import Console,Span,FRAME,Device


@dataclass(frozen=True)
class Evidence:
    ticket: object
    generation: int
    sequence: int
    stage: str


def reservations(console,regions):
    require(type(console) is Console and type(console.reserved) is tuple and
            type(console.backing) is tuple and type(regions) is tuple,'immutable inventory')
    aperture=console.protect()
    require(aperture.length==FRAME,'exact extent')
    names=[k for k,_ in regions]
    require(len(names)==len(set(names)) and {'RMRR','BAR0','BAR2'}<=set(names),'reserved names')
    spans=tuple(s for _,s in regions)+console.reserved
    for i,area in enumerate(spans):
        require(type(area) is Span,'span type')
        area.checked('pa',39)
        require(not any(area.collision(before) for before in spans[:i]),'reserve overlap')
    return aperture,spans


def orientation(route,console,owner,observed):
    # Four separate observations in logical TL, TR, BL, BR order. The
    # VBT hint cannot by itself establish the mounting or rotation owner.
    require(route.panel.profile.mounting==3,'unknown or conflicting mount')
    require(type(owner) is tuple and len(owner)==1 and type(owner[0]) is str and
            owner[0] in ('plane','composition'),'single transform')
    require(type(observed) is tuple and len(observed)==4,'orientation evidence')
    for point,pixel in zip(((0,0),(1919,0),(0,1199),(1919,1199)),observed):
        require(type(pixel) is tuple and len(pixel)==2 and all(type(x) is int for x in pixel)
                and physical(*point,owner)==pixel and
                console.transform('panel-absolute',*pixel)==point,'corner or inverse')


class Lease:
    """An additional proof layer over the RUN009 journal. Once only."""
    def __init__(self,chain,hand,console,regions,owner,*,observed):
        require(type(chain) is Chain and chain.holder is None and chain.state=='matched in memory' and
                type(hand) is Handover and chain.route.panel.profile==hand.journal.profile,
                'profile or graph')
        aperture,reserved=reservations(console,regions)
        orientation(chain.route,console,owner,observed)
        d=hand.pipe.device
        require(type(d) is Device and aperture==d.aperture and reserved==d.reserved,
                'device inventory')
        self.chain,self.hand,self.device=chain,hand,d
        self.ticket,self.snapshot=hand.begin(owner)
        self.chain.holder=self.ticket
        self.owner='firmware'
        self.before_stop=None
        self.stamp=None
        self.outstanding=None
        self.queue=hand.pipe.queue
        self.original=(aperture,reserved)
        self.generation=d.generation

    def adopt(self,stage,proof):
        d=self.device
        if (d.generation!=self.generation or self.chain.state!='matched in memory' or
                (d.aperture,d.reserved)!=self.original):
            self.stop()
            raise ValueError('changed ownership')
        try:
            self.hand.check(self.ticket,stage,proof)
        except ValueError:
            if self.hand.state=='retained':
                self.stop()
            raise
        if self.hand.state=='model_active':
            self.owner='model'

    def stop(self):
        require(self.owner in ('firmware','model'),'already stopped')
        # Revoke the adapter synchronously before taking the recovery snapshot.
        # The model is serialized. No call to an external transport is made.
        callback,self.before_stop=self.before_stop,None
        if callback is not None:
            callback(self)
        if self.hand.state!='retained':
            self.hand.stop(self.ticket)
        if self.chain.state=='matched in memory':
            self.chain.cancel(self.chain.ticket,holder=self.ticket)
        self.owner='retained'

    def _expected(self):
        h,d=self.hand,self.device
        q=self.queue
        if not (self.owner=='retained' and h.state=='retained' and
                self.ticket is h.ticket is h.journal.ticket is self.chain.holder and
                h.journal.held and h.journal.state=='retained' and
                h.pipe.device is q.device is h.journal.device is d and
                h.pipe.queue is h.journal.session is q and not h.pipe.accepting and
                (d.aperture,d.reserved)==self.original and
                self.chain.state==('held' if self.chain.pending else 'released')):
            return None
        if (d.quarantined or d.files or d.contexts or d.objects or d.fences or
                d.vmas or d.maps or d.slots or d.exports or d.rights or d.retired or
                q.pending or h.pipe.frames):
            return None
        i=len(h.journal.steps)
        if i==2:
            if h.pending:
                return h.pending[0]
            if self.chain.pending:
                return self.chain.pending[-1]
        return RESTORE[i]

    def _snapshot(self):
        h=self.hand
        return (self.device.generation,self.device.sequence,h.journal.steps,h.pending,
                tuple(self.chain.pending),self.chain.ticket,h.journal.invalidated_at)

    def cancel_request(self):
        # A cancelled observation never releases a reservation.
        self.outstanding=None

    def claim(self,stage):
        # Issuing a replacement revokes the first request. No capability
        # exists for a future, busy, pre-stop or already completed step.
        self.cancel_request()
        if type(stage) is not str or self._expected()!=stage:
            return None
        d=self.device
        proof=Evidence(self.ticket,d.generation,d.sequence,stage)
        self.outstanding=(proof,self._snapshot())
        return proof

    def release(self,proof,value):
        h,d=self.hand,self.device
        request=self.outstanding
        self.cancel_request()  # consume before testing reply, including failures
        require(self.owner=='retained','no pending recovery')
        stamp=d.generation,d.sequence
        if self.stamp is not None and stamp!=self.stamp:
            h.journal.steps=()
            h.journal.invalidated_at=h.stamp=self.stamp=None
            h.pending=h.required
            self.chain.state='held'
            self.chain.pending=list(self.chain.order)
            raise ValueError('repeat stop observations')
        require(request is not None and proof is request[0] and type(proof) is Evidence and
                proof.ticket is self.ticket and type(proof.generation) is int and
                type(proof.sequence) is int and type(proof.stage) is str and
                (proof.generation,proof.sequence)==stamp and proof.stage==self._expected()
                and self._snapshot()==request[1],'stale reply or incomplete drain')
        step=proof.stage
        if len(h.journal.steps)==2 and not h.pending and self.chain.pending:
            self.chain.undo(self.chain.ticket,step,value,holder=self.ticket)
        else:
            h.release(self.ticket,step,value)
        self.stamp=stamp
        if h.done:
            require(self.chain.state=='released','DSI remains')
            self.owner='restored in memory'
