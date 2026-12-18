"""Pure, deliberately restrictive model. Integers and labels only, no device handles."""
from dataclasses import dataclass
from functools import wraps
from threading import Lock

PAGE = 4096
FRAME = 1920 * 4800


class Refused(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise Refused(reason)


@dataclass(frozen=True)
class Span:
    domain: str
    start: int
    length: int

    def checked(self, domain, width, align=PAGE):
        need(type(domain) is str and type(self.domain) is str and domain==self.domain and type(self.start) is int and type(self.length) is int, 'space')
        need(0 < self.start < 1<<width and 0 < self.length <= (1<<width)-self.start, 'extent')
        need(not self.start % align and not self.length % align, 'alignment')
        return self

    def collision(self, b):
        need(self.domain==b.domain, 'untranslated')
        return self.start < b.start+b.length and b.start < self.start+self.length

    def inside(self, b):
        need(self.domain==b.domain, 'untranslated')
        return b.start<=self.start and self.start+self.length<=b.start+b.length


@dataclass(frozen=True)
class Console:
    # Aperture address != physical backing. Input pages must be translated independently.
    aperture: Span
    window: Span
    backing: tuple
    reserved: tuple
    geometry: tuple = (1200,1920,4800,32)
    logical: tuple = (1920,1200,1)

    def protect(self):
        need(type(self.geometry) is tuple and type(self.logical) is tuple and
             all(type(n) is int for n in self.geometry+self.logical),'geometry types')
        need(self.geometry==(1200,1920,4800,32) and self.logical==(1920,1200,1), 'geometry')
        a=self.aperture.checked('aperture',39)
        w=self.window.checked('aperture',39)
        need(a.length==256*1024**2 and w.inside(a) and w.length>=FRAME,'window')
        need(len(self.backing)==w.length//PAGE and self.reserved,'incomplete')
        for s in self.reserved:
            s.checked('pa',39)
        for i,s in enumerate(self.backing):
            s.checked('pa',39)
            need(s.length==PAGE and s.start==self.backing[0].start+i*PAGE,'sparse or duplicate')
            need(any(s.inside(h) for h in self.reserved),'unowned')
        return Span('ggtt',w.start-a.start,w.length)

    def permit(self, action):
        # Even a complete model does not make the firmware display available to a driver.
        return action in ('inventory','offline')

    def transform(self, kind, x, y):
        need(type(x) is int and type(y) is int,'coordinate')
        if kind=='relative':
            return x,y
        need(kind=='panel-absolute' and 0<=x<1200 and 0<=y<1920,'input')
        return y,1199-x


def connector(vbt, live, panel_id_matches):
    # Labels from already validated records, not an EDID/VBT decoder.
    if panel_id_matches is not True or vbt not in ('eDP','DSI') or vbt!=live:
        return 'UNKNOWN'
    return vbt


@dataclass(frozen=True)
class Cookie:
    domain: int
    generation: int
    iova: Span
    pa: Span
    bounce: bool = False

    def check(self, domain, generation, reserved):
        need(all(type(i) is int for i in (domain,generation,self.domain,self.generation)), 'typed identity')
        need((domain,generation)==(self.domain,self.generation) and domain>0 and generation>0,'ownership')
        need(type(self.pa) is Span and type(self.iova) is Span,'mapping')
        self.pa.checked('pa',39)
        self.iova.checked('iova',39)
        need(self.bounce is False and self.pa.length==self.iova.length,'bounce or extent')
        # rootnex_get_sgl compares address + size (not last byte) to addrhi.
        need(self.pa.start+self.pa.length <= (1<<39)-1,'possible copy buffer')
        need(not any(self.pa.collision(r.checked('pa',39)) for r in reserved),'protected')


# RUN005. This is a linearizable transition model, not an ioctl implementation.
# A Key denotes a validated reference held by the simulated kernel. Numeric
# slots are never capabilities. A newly minted key has distinct object identity.
@dataclass(frozen=True, eq=False)
class Key:
    kind: str
    slot: int
    serial: int


@dataclass(frozen=True)
class Translation:
    """One trusted map snapshot from the fixture, independent of the DDI list."""
    domain: int
    generation: int
    segments: tuple
    verified: bool
    in_sync: bool
    ggtt_inactive: bool = False


def locked(fn):
    @wraps(fn)
    def call(self, *args, **kw):
        with self._lock:
            return fn(self,*args,**kw)
    return call


class Device:
    """One device, one outstanding fence per BO, explicit per-context capabilities."""
    def __init__(self, domain, console, reservations, iommu):
        need(type(domain) is int and domain>0 and iommu=='verified','unknown translation')
        self._lock=Lock()
        self.aperture=console.protect()
        # A caller may supply a one-pass inventory. Freeze before both passes.
        reservations=tuple(reservations)
        fixed={}
        for kind,s in reservations:
            if kind in ('BAR0','BAR2','RMRR'):
                need(kind not in fixed,'ambiguous map')
                fixed[kind]=s.checked('pa',39)
        need('RMRR' in fixed and fixed['RMRR'].length==68*1024**2,'RMRR proof')
        need('BAR0' in fixed and fixed['BAR0'].length==16*1024**2,'BAR proof')
        fixed['BAR0'].checked('pa',39,16*1024**2)
        a=console.aperture
        a.checked('aperture',39,256*1024**2)
        need(fixed.get('BAR2')==Span('pa',a.start,a.length),'BAR2 window')
        need(not fixed['BAR0'].collision(fixed['BAR2']),'BAR overlap')
        for k in ('BAR0','BAR2'):
            need(not any(fixed[k].collision(x) for x in console.reserved+(fixed['RMRR'],)), 'BAR backing')
        self.reserved=tuple(x.checked('pa',39) for _,x in reservations)+console.reserved
        self.domain=domain
        self.generation=1
        self.objects={}
        self.vmas={}
        self.fences={}
        self.sequence=0
        self.quarantined=False

        self.processes={}
        self.files={}
        self.contexts={}
        self.rights={}       # handle -> (BO, exact recipient context)
        self.exports={}      # non-transferable one-shot import offers
        self.maps={}         # trusted translation identity, revoked on retirement
        self.slots={}        # file-local BO numbers
        self.retired=set()   # dead rights still pin the associated VMA
        self.audit=[]

    def _new(self, kind, slot):
        need(type(slot) is int and slot>0,'slot')
        self.sequence+=1
        return Key(kind,slot,self.sequence)

    def _live(self, key, table):
        need(type(key) is Key and key in table,'unknown or stale handle')
        return table[key]

    def _actor(self, actor):
        # The file and the task must both come from the trusted caller.
        need(type(actor) is tuple and len(actor)==3,'actor')
        proc,file,ctx=actor
        self._live(proc,self.processes)
        need(self._live(file,self.files) is proc and self._live(ctx,self.contexts) is file,
             'wrong process, file or context')
        return ctx

    def _open(self, kind, table, owner, slot):
        need(not self.quarantined,'quarantine')
        need(not any(k.slot==slot and v is owner for k,v in table.items()),'live id')
        k=self._new(kind,slot)
        table[k]=owner
        return k

    @locked
    def process(self, pid):
        return self._open('process',self.processes,self,pid)

    @locked
    def open_file(self, proc, number):
        self._live(proc,self.processes)
        return self._open('file',self.files,proc,number)

    @locked
    def context(self, proc, file, number):
        need(self._live(file,self.files) is proc,'file')
        return self._open('context',self.contexts,file,number)

    @locked
    def certify(self, proof):
        # Trusted fixture boundary. Never derive this certificate from a BO request.
        need(not self.quarantined and type(proof) is Translation,'proof')
        need(proof.verified is True and proof.in_sync is True and
             type(proof.ggtt_inactive) is bool,'unverified DMA')
        need(type(proof.domain) is int and type(proof.generation) is int and
             (proof.domain,proof.generation)==(self.domain,self.generation),'map epoch')
        need(type(proof.segments) is tuple and 0<len(proof.segments)<=256,'segment count')
        for n,c in enumerate(proof.segments):
            need(type(c) is Cookie,'DDI cookie')
            c.check(self.domain,self.generation,self.reserved)
            for x in proof.segments[:n]:
                need(not c.pa.collision(x.pa) and not c.iova.collision(x.iova),'segment alias')
            # Reservations include maps issued before BO creation. A later
            # create must not consume an alias retained across retirement.
            for other in self.maps.values():
                for x in other.segments:
                    need(not c.pa.collision(x.pa) and not c.iova.collision(x.iova),
                         'overlapping translation reservation')
        m=self._new('map',self.generation)
        self.maps[m]=proof
        return m

    @locked
    def cancel_map(self, m):
        """Trusted allocator abandons an unused reservation after rollback."""
        self._live(m,self.maps)
        need(not self.quarantined and
             not any(state['map'] is m for state in self.objects.values()),'map busy')
        del self.maps[m]

    @locked
    def translation_changed(self):
        # No mappings are released until quiescence and invalidation are proved.
        self.quarantined=True

    def _current(self, state):
        proof=self._live(state['map'],self.maps)
        need(not self.quarantined and not state['poisoned'] and
             proof.generation==self.generation and proof.domain==self.domain,'map unavailable')
        return proof

    @locked
    def create(self, actor, number, m, segments, length, *, zeroed, source='gem', fault=None):
        ctx=self._actor(actor)
        need(not self.quarantined and zeroed is True and source=='gem','allocation policy')
        need(type(number) is int and number>0 and (actor[1],number) not in self.slots,'BO slot')
        proof=self._live(m,self.maps)
        need(proof.generation==self.generation and type(segments) is tuple and
             len(segments)==len(proof.segments),'translation count')
        need(type(length) is int and 0<length<1<<39,'length')
        staged=[]
        try:
            need(fault!='allocation','injected allocation')
            for n,c in enumerate(segments):
                need(type(c) is Cookie,'cookie')
                c.check(self.domain,self.generation,self.reserved)
                need(c==proof.segments[n],'wrong translation')
                for bo in self.objects.values():
                    for x in bo['segments']:
                        need(not c.pa.collision(x.pa) and not c.iova.collision(x.iova),'alias')
                for phase in ('pin','map','sync'):
                    need(fault!=(phase,n),'injected '+phase)
                    staged.append((phase,n))
            need(sum(c.pa.length for c in segments)==length,'partial coverage')
            need(fault!='publish','injected publish')
        except Refused:
            self.audit.append(('rollback',tuple(reversed(staged))))
            raise
        bo=self._new('bo',number)
        self.objects[bo]=dict(owner=ctx,file=actor[1],map=m,length=length,segments=segments,
                              fence=None,poisoned=False,closing=False)
        self.slots[actor[1],number]=bo
        self.rights[bo]=(bo,ctx)
        return bo

    def _access(self, actor, handle, owner=False):
        ctx=self._actor(actor)
        bo,target=self._live(handle,self.rights)
        state=self._live(bo,self.objects)
        need(ctx is target and not state['closing'],'not authorized')
        need(not owner or (bo is handle and state['owner'] is ctx),'not owner')
        self._current(state)
        return bo,state

    def _share(self, actor, bo, recipient, export):
        self._access(actor,bo,True)
        target=self._actor(recipient)
        need(target is not actor[2],'self grant')
        h=self._new('offer' if export else 'grant',bo.slot)
        (self.exports if export else self.rights)[h]=(bo,target)
        return h

    @locked
    def grant(self, actor, bo, recipient):
        return self._share(actor,bo,recipient,False)

    @locked
    def export(self, actor, bo, recipient):
        return self._share(actor,bo,recipient,True)

    @locked
    def import_bo(self, actor, offer, domain):
        bo,target=self._live(offer,self.exports)
        need(self._actor(actor) is target and type(domain) is int and domain==self.domain,
             'unverified PRIME')
        state=self._live(bo,self.objects)
        self._current(state)
        need(not state['closing'] and bo in self.rights,'expired export')
        del self.exports[offer]
        self.rights[offer]=(bo,target)
        return offer   # owner retains the same identifier for revocation

    def _remove(self, h):
        if h in self.rights:
            del self.rights[h]
            if any(binding[1] is h for binding in self.vmas.values()):
                self.retired.add(h)
        self.exports.pop(h,None)

    @locked
    def revoke(self, actor, bo, h):
        self._access(actor,bo,True)
        need(type(h) is Key and h is not bo,'grant')
        item=self.rights.get(h) or self.exports.get(h)
        need(item is not None and item[0] is bo,'foreign grant')
        self._remove(h)

    @locked
    def bind(self, actor, h, span, *, synced, fault=None):
        bo,state=self._access(actor,h)
        need(state['fence'] is None and synced is True,'busy or unsynced')
        need(type(span) is Span and span.domain in ('ggtt','ppgtt'),'space')
        global_map=span.domain=='ggtt'
        span.checked(span.domain,32 if global_map else 48)
        if global_map:
            need(self._current(state).ggtt_inactive is True and bo is h and
                 not span.collision(self.aperture),'active/unknown or firmware GGTT')
        need(span.length==state['length'],'partial VMA')
        space=None if global_map else actor[2]
        for ctx,old in self.vmas:
            need(ctx is not space or not span.collision(old),'collision')
        need(fault!='map','injected VMA')
        self.vmas[space,span]=(bo,h)

    @locked
    def submit(self, actor, h, span, *, fault=None):
        bo,state=self._access(actor,h)
        need(type(span) is Span,'span')
        span.checked('ppgtt',48)
        need(self.vmas.get((actor[2],span))==(bo,h),'stale binding')
        need(state['fence'] is None and fault!='queue','pending or rejected')
        t=self._new('fence',self.generation)
        state['fence']=t
        self.fences[t]=bo
        return t

    @locked
    def complete(self, token, error=False):
        bo=self._live(token,self.fences)
        need(type(error) is bool and not self.quarantined,'completion')
        del self.fences[token]
        self.objects[bo].update(fence=None,poisoned=error)
        if error:
            self.quarantined=True

    @locked
    def unbind(self, actor, h, span, *, invalidate):
        bo,state=self._access(actor,h)
        need(type(span) is Span,'span')
        span.checked(span.domain,32 if span.domain=='ggtt' else 48)
        key=(None if span.domain=='ggtt' else actor[2],span)
        need(self.vmas.get(key)==(bo,h) and state['fence'] is None and
             invalidate is True,'unbind or TLB')
        del self.vmas[key]

    def _destroy(self, bo):
        state=self._live(bo,self.objects)
        need(not state['closing'],'double release')
        state['closing']=True
        for table in (self.rights,self.exports):
            for h,(obj,_) in list(table.items()):
                if obj is bo:
                    self._remove(h)

    @locked
    def close(self, actor, h):
        ctx=self._actor(actor)
        bo,target=self._live(h,self.rights)
        need(ctx is target,'not authorized')
        if h is bo:
            self._destroy(bo)
        else:
            self._remove(h)

    def _close_ctx(self, ctx):
        for bo,state in self.objects.items():
            if state['owner'] is ctx and not state['closing']:
                self._destroy(bo)
        for table in (self.rights,self.exports):
            for h,(_,recipient) in list(table.items()):
                if recipient is ctx:
                    self._remove(h)
        del self.contexts[ctx]

    @locked
    def close_context(self, actor):
        self._close_ctx(self._actor(actor))

    def _close_file(self, file):
        for ctx,f in list(self.contexts.items()):
            if f is file:
                self._close_ctx(ctx)
        del self.files[file]

    @locked
    def close_file(self, proc, file):
        need(self._live(file,self.files) is proc,'wrong file owner')
        self._close_file(file)

    @locked
    def exit_process(self, proc):
        self._live(proc,self.processes)
        for file,p in list(self.files.items()):
            if p is proc:
                self._close_file(file)
        del self.processes[proc]

    @locked
    def reap(self, *, invalidated):
        need(invalidated is True and not self.quarantined,'TLB proof')
        for key,(bo,h) in list(self.vmas.items()):
            if h in self.retired and self.objects[bo]['fence'] is None:
                del self.vmas[key]
        self.retired.intersection_update({h for _,h in self.vmas.values()})
        count=0
        for bo,state in list(self.objects.items()):
            if state['closing'] and state['fence'] is None:
                need(not any(obj is bo for obj,_ in self.vmas.values()),'mapped')
                del self.slots[state['file'],bo.slot]
                self.maps.pop(state['map'],None)
                del self.objects[bo]
                count+=1
        return count

    @locked
    def timeout(self):
        self.quarantined=True

    @locked
    def recover(self, quiesced, invalidated):
        need(self.quarantined and quiesced is True and invalidated is True,'unsafe recovery')
        for state in self.objects.values():
            state.update(fence=None,poisoned=True,closing=True)
        self.rights.clear()
        self.exports.clear()
        self.vmas.clear()
        self.retired.clear()
        self.maps.clear()
        self.fences.clear()
        self.generation+=1
        self.quarantined=False
