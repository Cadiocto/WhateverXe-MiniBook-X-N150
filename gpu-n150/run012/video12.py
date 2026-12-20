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

    def decoded(self,t,us,planes,data,reference):
        need(not self.closed and type(us) is int and us>=0,'completion clock')
        self.s.decoded(t)
        if not self.s.handoff(t,planes,data,reference):
            self.s.count['superseded']+=1
            return False
        self.ready[t.serial]=us
        self.waiting[t]='submitted'
        return True

    def render(self,t):
        need(self.waiting.get(t)=='submitted','render once')
        self.s.signal(t,'render')
        self.waiting[t]='rendered'

    def vblank(self,us,t=None):
        need(not self.closed and type(us) is int and us>self.last,'vblank clock')
        if t is None:
            need(self.front is not None,'nothing to repeat')
            self.s.count['repeat']+=1
        else:
            need(self.waiting.get(t)=='rendered' and t.generation==self.s.generation and
                 t.serial>self.displayed and us>=self.ready[t.serial],'stale or premature flip')
            if self.front is not None:self.waiting[self.front]='replaced'
            self.front=t
            self.displayed=t.serial
            self.waiting[t]='front'
            self.s.count['shown']+=1
        self.events.append((us,self.displayed))
        self.last=us

    def cancel(self,t):
        need(self.waiting.get(t) in ('submitted','rendered'),'in use or stale')
        # Cancellation is logical. A submitted buffer is still owned by the GPU.
        self.waiting[t]='cancel-'+self.waiting[t]
        self.s.count['cancelled']+=1

    def complete_cancel(self,t):
        need(self.waiting.get(t)=='cancel-submitted','not pending')
        self.s.signal(t,'render')
        self.waiting[t]='cancel-rendered'

    def idle(self,t):
        need(self.waiting.get(t) in ('cancel-rendered','replaced'),'retained')
        self.s.signal(t,'idle')
        self.waiting[t]='idle'

    def release(self,t,invalidated):
        need(self.waiting.get(t)=='idle' and invalidated is True,'pending or invalidation missing')
        self.s.release(t,True)
        del self.waiting[t]
        del self.ready[t.serial]

    def stop(self,scanout_stopped):
        need(not self.closed and scanout_stopped is True and
             set(self.s.pending)==set(self.waiting),'scanout or decoder active')
        self.closed=True
        self.s.pipe.drain()
        if self.front is not None:
            self.waiting[self.front]='replaced'
            self.front=None
        for t in self.waiting:
            if self.waiting[t] in ('submitted','rendered'):self.cancel(t)
