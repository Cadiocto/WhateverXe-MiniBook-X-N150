"""Pure, serial display recovery journal. No hardware commands or timeouts."""
from dataclasses import dataclass
from panel import Profile, require
from present import Present

# Evidence is cumulative. A stopped pipe alone cannot show successful rollback.
RESTORE = ('writers_drained','scanout_stopped','tlb_invalidated','gop_verified',
           'orientation_verified','brightness_verified','frame_verified')


@dataclass(frozen=True)
class Backup:
    physical: tuple
    logical: tuple
    pitch: int
    bpp: int
    period: int
    duty: int
    fallback_sha256: str


class Journal:
    def __init__(self,profile,backup,*,session=None):
        require(session is None or type(session) is Present,'session')
        self.session=session
        self.device=None if session is None else session.device
        self.invalidated_at=None
        require(type(profile) is Profile and not profile.permitted,'inventory only')
        require(type(backup) is Backup and backup.physical==profile.active==(1200,1920)
                and backup.logical==(1920,1200) and backup.pitch==4800 and backup.bpp==32
                and type(backup.period) is int and type(backup.duty) is int and
                0<=backup.duty<=backup.period and 0<backup.period<0xffffffff and
                backup.fallback_sha256=='db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720',
                'unconfirmed backup')
        self.original=backup
        self.profile=profile
        self.state='fallback'
        self.applied=backup.duty
        self.pending=None
        self.held=False
        self.steps=()
        self.ticket=None

    def begin(self):
        require(self.state=='fallback' and not self.held,'busy')
        self.invalidated_at=None
        self.state='simulated'
        self.held=True
        self.ticket=object()
        self.steps=()
        return self.ticket

    def request(self,ticket,level):
        require(self.state=='simulated' and ticket is self.ticket and self.pending is None,
                'stale or pending')
        self.pending=self.profile.pwm.scale(level,self.original.period)
        return self.pending

    def observed(self,ticket,period,duty):
        require(self.state=='simulated' and ticket is self.ticket and self.pending is not None,
                'unexpected brightness report')
        if type(period) is not int or type(duty) is not int or period!=self.original.period or duty!=self.pending:
            self.stop(ticket)
            raise ValueError('brightness unverified')
        self.applied=duty
        self.pending=None

    def stop(self,ticket):
        require(self.state=='simulated' and ticket is self.ticket,'stale stop')
        self.state='retained'
        self.pending=None

    def proof(self,ticket,kind,value):
        require(self.state=='retained' and ticket is self.ticket and
                kind==RESTORE[len(self.steps)],'order')
        # In a combined model a Boolean cannot override observable live resources.
        # Check again at each later step to catch interleaved submissions.
        if self.session is not None and self.session.device is not self.device:
            self.steps=()
            self.invalidated_at=None
            raise ValueError('different device')
        if self.session is not None and len(self.steps)>=2:
            q=self.session
            d=q.device
            # A complete allocation/reap or reset can leave every table empty
            # again. Device._new advances sequence, recover advances generation.
            checkpoint=(d.generation,d.sequence)
            stale=len(self.steps)>2 and checkpoint!=self.invalidated_at
            if (stale or d.quarantined or q.pending or d.fences or d.exports or
                    d.objects or d.vmas or d.maps or d.rights or d.retired or d.slots):
                if len(self.steps)>2:
                    self.steps=()
                    self.invalidated_at=None
                raise ValueError('stale or busy display resources')
        if kind=='gop_verified':
            require(type(value) is Backup and value==self.original,'GOP mismatch')
        elif kind=='brightness_verified':
            require(type(value) is int and value==self.original.duty,'brightness mismatch')
            self.applied=value
        else:
            require(value is True,'no positive evidence')
        if self.session is not None and kind=='tlb_invalidated':
            self.invalidated_at=checkpoint
        self.steps+=kind,
        if self.steps==RESTORE:
            self.ticket=None
            self.held=False
            self.state='fallback'
