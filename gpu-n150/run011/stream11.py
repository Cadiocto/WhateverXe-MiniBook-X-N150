"""One ordered source, multiple in-flight linear YUV frames. Synthetic only."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run010'))
from planes10 import Pipeline,Surface,need,show
from video9 import Refused


@dataclass(frozen=True,eq=False)
class Submission:
    serial:int
    generation:int
    token:object


class Stream:
    def __init__(self,pipe,consumer):
        need(type(pipe) is Pipeline and not pipe.frames,'exclusive empty queue')
        self.pipe,self.consumer=pipe,consumer
        self.generation=self.last=0
        self.layout=None
        self.pending={}
        self.count=Counter()

    def format(self,layout):
        need(type(layout) is Surface,'layout')
        layout.checked(layout.uv+layout.stride*(layout.height//2))
        need(self.pipe.accepting and not self.pipe.device.quarantined,'paused')
        if self.layout!=layout:
            self.generation+=1
            self.layout=layout

    def submit(self,serial,row):
        need(type(serial) is int and self.last<serial<1<<64 and self.layout is not None,'frame order')
        need(type(row) is tuple and len(row)==3,'slot')
        t=self.pipe.submit(*row,self.layout)
        receipt=Submission(serial,self.generation,t)
        self.count['missing']+=serial-self.last-1
        self.count['submitted']+=1
        self.last=serial
        self.pending[receipt]=self.layout
        return receipt

    def _active(self,t):
        need(type(t) is Submission and t in self.pending,'stale completion')
        return self.pending[t]

    def decoded(self,t):
        self._active(t)
        self.pipe.decoded(t.token)
        self.count['decoded']+=1

    def handoff(self,t,planes,data,ref):
        layout=self._active(t)
        need(self.pipe.frames[t.token].state=='ready','decode first')
        if t.generation!=self.generation:
            self.discard(t)
            return False
        try:
            show(self.pipe,t.token,self.consumer,1,layout,planes,data,ref)
        except Refused:
            self.count['rejected']+=1
            self.discard(t)
            raise
        self.count['imported']+=1
        return True

    def discard(self,t):
        self._active(t)
        self.pipe.retire(t.token,discard=True,invalidated=True)
        self.count['discarded']+=1
        del self.pending[t]

    def signal(self,t,event):
        self._active(t)
        need(type(event) is str and event in ('render','idle'),'unknown event')
        self.pipe.signal(t.token,event)
        self.count[event]+=1

    def release(self,t,invalidated):
        self._active(t)
        self.pipe.retire(t.token,invalidated=invalidated)
        del self.pending[t]
        self.count['released']+=1

    def results(self):
        return dict(model=dict(self.count),pending=len(self.pending),
                    scanout='NOT TESTED',vcs='NOT TESTED',decoder='SYNTHETIC')
