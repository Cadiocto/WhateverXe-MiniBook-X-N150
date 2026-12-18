"""Pure, deliberately restrictive model. Integers and labels only, no device handles."""
from dataclasses import dataclass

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
        need(type(domain) is str and domain==self.domain and type(self.start) is int and type(self.length) is int, 'space')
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
        self.pa.checked('pa',39)
        self.iova.checked('iova',39)
        need(self.bounce is False and self.pa.length==self.iova.length,'bounce or extent')
        # rootnex_get_sgl compares address + size (not last byte) to addrhi.
        need(self.pa.start+self.pa.length <= (1<<39)-1,'possible copy buffer')
        need(not any(self.pa.collision(r.checked('pa',39)) for r in reserved),'protected')


class Device:
    """Abstract one-device GEM/PRIME, one outstanding fence per BO, no privileged operations."""
    def __init__(self, domain, console, reservations, iommu):
        need(type(domain) is int and domain>0 and iommu=='verified','unknown translation')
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

    def create(self, obj, cookie, zeroed=True, source='gem'):
        need(not self.quarantined and obj not in self.objects and zeroed is True,'allocation')
        need(source=='gem','USERPTR/notifier unavailable')
        cookie.check(self.domain,self.generation,self.reserved)
        for state in self.objects.values():
            old=state['cookie']
            need(not old.pa.collision(cookie.pa) and not old.iova.collision(cookie.iova),'alias')
        self.objects[obj]=dict(cookie=cookie, refs=1, fence=None, poisoned=False)

    def prime(self, obj, domain):
        need(type(domain) is int and domain==self.domain and not self.quarantined,'cross-device PRIME')
        state=self.objects[obj]
        need(not state['poisoned'] and state['refs']>0,'stale export')
        state['refs']+=1

    def bind(self, obj, space, ctx, span, synced=True):
        state=self.objects[obj]
        need(not self.quarantined and not state['poisoned'] and state['fence'] is None,'busy')
        need(type(ctx) is int and ((space=='ggtt' and ctx==0) or
                                 (space=='ppgtt' and ctx>0)), 'context')
        # 32 bits is an upper bound for this synthetic GGTT, not a measured GGMS.
        span.checked(space,32 if space=='ggtt' else 48)
        if space=='ggtt':
            need(not span.collision(self.aperture),'firmware GGTT')
        state['cookie'].check(self.domain,self.generation,self.reserved)
        need(synced is True and span.length==state['cookie'].pa.length,'sync or length')
        for (kind,c,old) in self.vmas:
            if (kind,c)==(space,ctx):
                need(not span.collision(old),'collision')
        self.vmas[space,ctx,span]=obj

    def submit(self, ctx, span, expected):
        need(type(ctx) is int and ctx>0,'context')
        span.checked('ppgtt',48)
        key=('ppgtt',ctx,span)
        need(not self.quarantined and self.vmas.get(key)==expected and expected in self.objects,'stale')
        state=self.objects[expected]
        need(not state['poisoned'] and state['fence'] is None,'pending or error')
        self.sequence+=1
        token=(self.generation,ctx,self.sequence)
        state['fence']=token
        self.fences[token]=expected
        return token

    def complete(self, token, error=False):
        need(type(token) is tuple and len(token)==3 and all(type(v) is int for v in token),'token type')
        need(type(error) is bool,'error status')
        need(token in self.fences and not self.quarantined,'duplicate or stale signal')
        state=self.objects[self.fences.pop(token)]
        state.update(fence=None,poisoned=error)

    def unbind(self, key, invalidate):
        space,ctx,span=key
        need(type(ctx) is int and key in self.vmas,'binding key')
        span.checked(space,32 if space=='ggtt' else 48)
        state=self.objects[self.vmas[key]]
        need(not self.quarantined and state['fence'] is None and invalidate is True,'no TLB proof')
        del self.vmas[key]

    def close(self, obj):
        state=self.objects[obj]
        if state['refs']==1:
            need(not self.quarantined and state['fence'] is None and obj not in self.vmas.values(),'pinned')
            del self.objects[obj]
        else:
            state['refs']-=1

    def timeout(self):
        self.quarantined=True

    def recover(self, quiesced, invalidated):
        need(self.quarantined and quiesced is True and invalidated is True,'unsafe recovery')
        for state in self.objects.values():
            state.update(fence=None,poisoned=True)
        self.vmas.clear()
        self.fences.clear()
        self.generation+=1
        self.quarantined=False
