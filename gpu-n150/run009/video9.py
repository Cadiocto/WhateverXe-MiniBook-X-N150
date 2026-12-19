"""Serialized model. No real decoder, mappings, descriptor imports or waits."""
from pathlib import Path
from dataclasses import dataclass
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run008'))
from present import Present,Refused,need
from safety import Span,Key


@dataclass(frozen=True)
class Surface:
    format:str
    width:int
    height:int
    stride:int
    uv:int
    modifier:str='LINEAR'

    def checked(self,length):
        # One synthetic BO, two non-overlapping 4:2:0 planes. Heights refer
        # to storage. Imported tiling or compression needs a different proof.
        need(all(type(n) is int and 0<n<=0xffffffff for n in
             (self.width,self.height,self.stride,self.uv,length)),'surface size')
        need(type(self.format) is str and type(self.modifier) is str and
             self.format in ('NV12','P010') and self.modifier=='LINEAR','unsupported format')
        sample=2 if self.format=='P010' else 1
        need(not (self.width%2 or self.height%2 or self.stride%(2*sample) or
                  self.uv%(2*sample)) and self.stride>=sample*self.width,'subsampling')
        need(self.stride*self.height<=self.uv and
             self.uv+self.stride*(self.height//2)<=length,'plane bounds')


@dataclass
class Frame:
    owner:tuple
    bo:Key
    span:Span
    surface:Surface
    decode:Key
    state:str='decoding'
    display:object=None


class Pipeline:
    """One serialized pipeline for a model device. Producers keep handles until close."""
    def __init__(self,queue):
        need(type(queue) is Present and not queue.pending,'model queue')
        self.queue=queue
        self.device=queue.device
        self.frames={}
        self.accepting=True

    def _frame(self,token,*states):
        need(self.queue.device is self.device and not self.device.quarantined and
             type(token) is object and token in self.frames and self.frames[token].state in states,'stale or out of order')
        return self.frames[token]

    def submit(self,actor,bo,span,surface,*,fault=None):
        d=self.device
        need(self.accepting and self.queue.device is d and not d.quarantined and
             fault in (None,'queue') and type(bo) is Key and type(span) is Span and
             type(surface) is Surface,'input')
        need(all(f.bo is not bo for f in self.frames.values()),'decode slot busy')
        need(type(actor) is tuple and len(actor)==3 and bo in d.objects and
             d.objects[bo]['owner'] is actor[2],'producer rights')
        surface.checked(span.length)
        fence=d.submit(actor,bo,span,fault=fault)
        token=object()
        self.frames[token]=Frame(actor,bo,span,surface,fence)
        return token

    def decoded(self,token,*,error=False):
        f=self._frame(token,'decoding')
        self.device.complete(f.decode,error=error)
        f.state='failed' if error else 'ready'

    def present(self,token,consumer,domain,layout,*,fault=None):
        f=self._frame(token,'ready')
        need(self.accepting and type(layout) is Surface and layout==f.surface,'consumer layout')
        # Equality alone admits e.g. a float width equal to an int width.
        layout.checked(f.span.length)
        try:
            f.display=self.queue.queue(f.owner,f.bo,consumer,f.span,domain,fault=fault)
        except Refused:
            f.state='discard'
            raise
        f.state='presenting'

    def signal(self,token,event):
        f=self._frame(token,'presenting')
        self.queue.event(f.display,event)
        if f.display not in self.queue.pending:
            f.state='failed' if event=='error' else 'idle'

    def retire(self,token,*,invalidated,discard=False):
        f=self._frame(token,'idle','ready','discard')
        need(type(discard) is bool and discard==(f.state!='idle'),'explicit discard')
        # A failed queue may have left an imported VMA. Retain the slot
        # until the revocation and address-translation barrier have completed.
        self.device.reap(invalidated=invalidated)
        del self.frames[token]

    def drain(self):
        self.accepting=False

    def recover(self,*,decoder_stopped,renderer_stopped,scanout_stopped,invalidated):
        need(self.queue.device is self.device and decoder_stopped is True,'decoder active')
        self.queue.recovery(renderer_stopped=renderer_stopped,scanout_stopped=scanout_stopped,
                            invalidated=invalidated)
        self.accepting=False
        self.frames.clear()
