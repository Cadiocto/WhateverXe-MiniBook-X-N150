import json,unittest
from dataclasses import replace
from stream11 import Stream,Surface,Refused
from test_video9 import scene,empty
from planes10 import Plane


def sample(fmt,serial):
    step=1 if fmt=='NV12' else 2
    layout=Surface(fmt,64,32,144,4800)
    blob=bytearray(b'\x79'*8192)
    ref=[]
    for y in range(48):
        start=y*144 if y<32 else (y-32)*144+4800
        values=tuple((serial+17*x+37*y)%(256 if step==1 else 1024) for x in range(64))
        ref.append(values)
        for x,v in enumerate(values):
            startx=start+x*step
            blob[startx:startx+step]=(v if step==1 else v<<6).to_bytes(step,'little')
    return layout,(Plane(0,0,144),Plane(0,4800,144)),bytes(blob),tuple(ref)


def stream():
    pipe,a,b,rows=scene(3)
    return Stream(pipe,b),a,b,[r[:3] for r in rows]


def shutdown(s,a,b):
    s.pipe.drain()
    d=s.pipe.device
    d.exit_process(a[0])
    d.exit_process(b[0])
    d.reap(invalidated=True)


def series(first):
    s,a,b,rows=stream()
    for i in range(1,97):
        fmt=first if ((i-1)//24)%2==0 else ('NV12' if first=='P010' else 'P010')
        layout,planes,data,ref=sample(fmt,i)
        s.format(layout)
        t=s.submit(i+(i//16),rows[i%3])
        s.decoded(t)
        s.handoff(t,planes,data,ref)
        for event in (('idle','render') if i%2 else ('render','idle')):
            s.signal(t,event)
        s.release(t,True)
    shutdown(s,a,b)
    return s


class Series(unittest.TestCase):
    def test_long(self):
        for fmt in ('NV12','P010'):
            s=series(fmt)
            self.assertEqual(s.results()['model'],dict(submitted=96,decoded=96,imported=96,
                             render=96,idle=96,released=96,missing=6))
            self.assertEqual(s.generation,4)
            self.assertEqual(s.results()['scanout'],'NOT TESTED')
            empty(self,s.pipe)

    def test_switch_and_late_release(self):
        for first in ('NV12','P010'):
            s,a,b,rows=stream()
            f,*data=sample(first,1)
            g,*alternative=sample('NV12' if first=='P010' else 'P010',3)
            s.format(f)
            t=s.submit(1,rows[0])
            old=s.submit(2,rows[1])
            s.decoded(t)
            s.handoff(t,*data)
            s.signal(t,'render')
            s.format(g)
            with self.assertRaises(Refused):s.submit(3,rows[0])
            fresh=s.submit(3,rows[2])
            s.decoded(fresh)
            s.handoff(fresh,*alternative)
            s.format(f)
            s.decoded(old)
            self.assertFalse(s.handoff(old,*data))
            with self.assertRaises(Refused):s.release(t,True)
            s.signal(t,'idle')
            with self.assertRaises(Refused):s.release(t,False)
            s.release(t,True)
            again=s.submit(4,rows[0])
            for stolen in (t,replace(again),old):
                with self.assertRaises(Refused):s.signal(stolen,'idle')
            s.decoded(again)
            s.discard(again)
            s.signal(fresh,'idle')
            s.signal(fresh,'render')
            s.release(fresh,True)
            self.assertEqual(s.count['discarded'],2)
            self.assertEqual(s.count['missing'],0)
            shutdown(s,a,b)
            empty(self,s.pipe)

    def test_corruption_and_reuse(self):
        for f in ('NV12','P010'):
            s,a,b,rows=stream()
            layout,planes,data,ref=sample(f,1)
            s.format(layout)
            for i,offset in enumerate((0,4800,4800+15*144+63,144*31+21),1):
                t=s.submit(i,rows[0])
                with self.assertRaises(Refused):s.submit(i,rows[1])
                s.decoded(t)
                corrupt=data[:offset]+bytes([data[offset]^1])+data[offset+1:]
                with self.assertRaises(Refused):s.handoff(t,planes,corrupt,ref)
                self.assertFalse(s.pending or s.pipe.queue.pending)
            self.assertEqual(s.count['rejected'],4)
            self.assertEqual(s.count['imported'],0)
            shutdown(s,a,b)
            empty(self,s.pipe)


if __name__=='__main__':
    print(json.dumps({f:series(f).results() for f in ('NV12','P010')},indent=2))
