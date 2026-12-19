"""Partial adoption and rollback ledger for synthetic inputs. No display backend."""
from video9 import Pipeline,need
from recovery import Journal,RESTORE
from panel import physical
from dataclasses import dataclass


@dataclass(frozen=True)
class Snapshot:
    raster:tuple
    duty:int
    period:int
    owner:tuple
    binding:object


# These are observations, not a power or register programming sequence.
CHECKS=('profile_matched','firmware_readout','buffer_reserved','sync_bound',
        'surface_latched','first_frame','brightness_readback')
UNDO={'buffer_reserved':'buffer_detached','sync_bound':'sync_detached',
      'surface_latched':'firmware_surface_confirmed','first_frame':'frame_retired',
      'brightness_readback':'light_control_released'}


class Handover:
    def __init__(self,journal,pipe):
        need(type(journal) is Journal and type(pipe) is Pipeline and journal.session is pipe.queue and
             journal.device is pipe.device and pipe.accepting and not pipe.frames,'binding')
        self.journal,self.pipe=journal,pipe
        self.ticket=None
        self.state='fallback'
        self.checked=()
        self.pending=()
        self.request=None
        self.stamp=None
        self.done=False
        pipe.drain()

    def begin(self,owner):
        need(self.state=='fallback' and not self.done and not self.pipe.device.quarantined,'busy')
        need(type(owner) is tuple and len(owner)==1 and type(owner[0]) is str and
             owner in (('plane',),('composition',)),'exactly one future rotation')
        physical(0,0,owner)
        self.ticket=self.journal.begin()
        b=self.journal.original
        self.request=Snapshot((*b.physical,b.pitch,b.bpp),b.duty,b.period,owner,object())
        self.state='checking'
        return self.ticket,self.request

    def _active(self,ticket):
        need(ticket is self.ticket and ticket is not None and
             self.journal.ticket is ticket and self.journal.held,'stale attempt')
        need(self.journal.session is self.pipe.queue and
             self.pipe.queue.device is self.pipe.device is self.journal.device,'device changed')

    def check(self,ticket,step,proof):
        self._active(ticket)
        need(self.state=='checking' and type(step) is str and step==CHECKS[len(self.checked)],'stage')
        # A failed readback cannot prove a partially attempted effect was absent.
        if step in UNDO:
            self.pending=(UNDO[step],)+self.pending
        if step in ('surface_latched','first_frame','brightness_readback'):
            valid=(type(proof) is Snapshot and proof.binding is self.request.binding and
                   type(proof.duty) is int and type(proof.period) is int and
                   type(proof.owner) is tuple and all(type(v) is str for v in proof.owner) and
                   type(proof.raster) is tuple and all(type(v) is int for v in proof.raster)
                   and proof==self.request)
        elif step=='firmware_readout':
            valid=proof is self.journal.original
        else:
            valid=proof is True
        if not valid or self.pipe.device.quarantined:
            self.stop(ticket)
            raise ValueError('incomplete adoption')
        self.checked+=step,
        if self.checked==CHECKS:
            self.state='model_active'
            self.pipe.accepting=True

    def stop(self,ticket):
        self._active(ticket)
        need(self.state in ('checking','model_active'),'duplicate stop')
        self.pipe.drain()
        self.required=self.pending
        self.journal.stop(ticket)
        self.state='retained'

    def release(self,ticket,step,proof):
        self._active(ticket)
        need(self.state=='retained' and not self.pipe.accepting,'no drain')
        d=self.pipe.device
        # Both controller stops precede reverse release, including a failed
        # stage. Reuse the complete RUN008 invalidation and restoration gate.
        j=self.journal
        if len(j.steps)>=2:
            stamp=d.generation,d.sequence
            if (self.pipe.frames or d.quarantined or d.fences or self.pipe.queue.pending or
                    d.objects or d.vmas or d.maps or d.rights or d.retired or d.exports or d.slots or
                    (self.stamp is not None and self.stamp!=stamp)):
                self.stamp=None
                self.pending=self.required
                j.steps=()
                j.invalidated_at=None
                raise ValueError('resources changed, repeat stop proofs')
            self.stamp=stamp
            if self.pending:
                need(step==self.pending[0] and proof is True,'release order or missing readback')
                self.pending=self.pending[1:]
                return
        j.proof(ticket,step,proof)
        if not j.held:
            self.state='fallback'
            self.done=True
            self.ticket=None
