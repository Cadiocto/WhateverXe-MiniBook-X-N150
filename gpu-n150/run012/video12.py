"""Serial ledger for one synthetic Present swap chain, times in microseconds."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run011'))
from stream11 import Stream,Refused,need


class Screen:
    def __init__(self,stream):
        need(type(stream) is Stream and not stream.pending,'empty stream')
        self.s=stream
        self.ready={}
        self.events=[]
        self.last=-1
        self.front=None
        self.displayed=0
        self.waiting={}
        self.closed=False

    def _check(self,t,*states):
        # The stream may have been drained or signalled independently. Reconcile
        # its opaque ticket and the live fence before committing a screen event.
        self.s._active(t)
        state=self.waiting.get(t)
        need(state in states,'unexpected presentation state')
        pipe=self.s.pipe
        f=pipe._frame(t.token,'idle' if state=='idle' else 'presenting')
        if state=='idle':
            need(f.display not in pipe.queue.pending,'display still pending')
            return
        need(f.display in pipe.queue.pending,'missing presentation ticket')
        fence,seen=pipe.queue.pending[f.display]
        expected=set() if state in ('submitted','cancel-submitted') else {'render'}
        need(seen==expected and pipe.device.fences.get(fence) is f.bo and
             f.bo in pipe.device.objects and pipe.device.objects[f.bo]['fence'] is fence,
             'lost fence or unexpected display event')

    def decoded(self,t,us,planes,data,reference):
        need(not self.closed and self.s.pipe.accepting and type(us) is int and 0<=us<1<<64,'completion clock')
        self.s.decoded(t)
        if not self.s.handoff(t,planes,data,reference):
            self.s.count['superseded']+=1
            return False
        self.ready[t.serial]=us
        self.waiting[t]='submitted'
        return True

    def render(self,t):
        self._check(t,'submitted')
        self.s.signal(t,'render')
        self.waiting[t]='rendered'

    def vblank(self,us,t=None):
        need(not self.closed and self.s.pipe.accepting and type(us) is int and self.last<us<1<<64,'vblank clock')
        if self.front is not None:self._check(self.front,'front')
        if t is None:
            need(self.front is not None,'nothing to repeat')
            self.s.count['repeat']+=1
        else:
            self._check(t,'rendered')
            need(t.generation==self.s.generation and
                 t.serial>self.displayed and us>=self.ready[t.serial],'stale or premature flip')
            if self.front is not None:self.waiting[self.front]='replaced'
            self.front=t
            self.displayed=t.serial
            self.waiting[t]='front'
            self.s.count['shown']+=1
        self.events.append((us,self.displayed))
        self.last=us

    def cancel(self,t):
        self._check(t,'submitted','rendered')
        # Cancellation is logical. A submitted buffer is still owned by the GPU.
        self.waiting[t]='cancel-'+self.waiting[t]
        self.s.count['cancelled']+=1

    def complete_cancel(self,t):
        self._check(t,'cancel-submitted')
        self.s.signal(t,'render')
        self.waiting[t]='cancel-rendered'

    def idle(self,t):
        self._check(t,'cancel-rendered','replaced')
        self.s.signal(t,'idle')
        self.waiting[t]='idle'

    def release(self,t,invalidated):
        self._check(t,'idle')
        need(invalidated is True,'invalidation missing')
        self.s.release(t,True)
        del self.waiting[t]
        del self.ready[t.serial]

    def stop(self,scanout_stopped):
        need(not self.closed and scanout_stopped is True and
             set(self.s.pending)==set(self.waiting),'scanout or decoder active')
        for t in self.waiting:
            self._check(t,'submitted','rendered','front','replaced','cancel-submitted','cancel-rendered','idle')
        self.closed=True
        self.s.pipe.drain()
        if self.front is not None:
            self.waiting[self.front]='replaced'
            self.front=None
        for t in self.waiting:
            if self.waiting[t] in ('submitted','rendered'):self.cancel(t)
