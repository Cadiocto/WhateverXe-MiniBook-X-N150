from itertools import permutations
from pathlib import Path
import sys
import unittest
from present import Present,Refused
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run007'))
from test_batch import fixture
from batch import prepare
from test_safety import user


def setup(count=1):
    d,a,r=fixture()
    b=user(d,12)
    return Present(d),a,b,r,prepare(d,a,r[:count])


class Transfers(unittest.TestCase):
    def empty(self,d):
        for attr in ('objects','maps','vmas','fences','slots','rights','retired','exports'):
            self.assertFalse(getattr(d,attr))

    def test_present_and_close_permutations(self):
        for order in permutations(('render','idle','producer','consumer')):
            queue,a,b,r,(bo,)=setup()
            d=queue.device
            t=queue.queue(a,bo,b,r[0][2],1)
            seen=set()
            for item in order:
                if item in ('producer','consumer'):
                    d.exit_process((a if item=='producer' else b)[0])
                else:
                    queue.event(t,item)
                seen.add(item)
                with self.assertRaises(Refused):
                    d.reap(invalidated=False)
                d.reap(invalidated=True)
                release={'render','idle','producer'}<=seen
                self.assertEqual(len(d.maps),int(not release))
                self.assertEqual(len(d.objects),int(not release))
            self.empty(d)
            self.assertFalse(queue.pending)

    def test_nonreusable_completion(self):
        q,a,b,r,(bo,)=setup()
        d=q.device
        for first in ('render','idle'):
            t=q.queue(a,bo,b,r[0][2],1)
            q.event(t,first)
            with self.assertRaises(Refused):
                q.event(t,first)
            with self.assertRaises(Refused):
                q.queue(a,bo,b,r[0][2],1)
            q.event(t,('idle' if first=='render' else 'render'))
            with self.assertRaises(Refused):
                q.event(t,'error')
            d.reap(invalidated=True)
        d.close(a,bo)
        d.reap(invalidated=True)
        self.empty(d)

    def test_partial_transaction(self):
        for fault,domain in [('map',1),('queue',1),(None,2)]:
            q,a,b,r,(bo,)=setup()
            d=q.device
            with self.assertRaises(Refused):
                q.queue(a,bo,b,r[0][2],domain,fault=fault)
            self.assertFalse(d.exports or d.fences or q.pending)
            self.assertEqual(set(d.rights),{bo})
            self.assertEqual(len(d.retired),int(fault=='queue'))
            d.reap(invalidated=True)
            self.assertEqual(len(d.vmas),1)
            d.close(a,bo)
            self.assertEqual(d.reap(invalidated=True),1)
            self.empty(d)

    def test_error_or_timeout(self):
        for fail in ('error','timeout'):
            q,a,b,r,handles=setup(2)
            d=q.device
            t,u=[q.queue(a,h,b,r[i][2],1) for i,h in enumerate(handles)]
            if fail=='timeout':
                d.timeout()
            else:
                q.event(t,'error')
            d.exit_process(b[0])
            d.exit_process(a[0])
            for bad in range(7):
                with self.assertRaises(Refused):
                    q.recovery(renderer_stopped=bool(bad&1),scanout_stopped=bool(bad&2),
                               invalidated=bool(bad&4))
                self.assertEqual(len(d.maps),2)
                with self.assertRaises(Refused):
                    q.event(u,'idle')
            q.recovery(renderer_stopped=True,scanout_stopped=True,invalidated=True)
            with self.assertRaises(Refused):
                q.event(u,'render')
            self.assertEqual(d.reap(invalidated=True),2)
            self.empty(d)

    def test_three_buffers_after_close(self):
        edges=tuple((n,phase) for n in range(3) for phase in ('idle','render'))
        for order in permutations(edges):
            q,a,b,r,handles=setup(3)
            d=q.device
            tickets=[q.queue(a,h,b,r[i][2],1) for i,h in enumerate(handles)]
            d.exit_process(b[0])
            d.exit_process(a[0])
            self.assertEqual(d.reap(invalidated=True),0)
            remaining=set(tickets)
            for pos,(i,phase) in enumerate(order):
                t=tickets[i]
                q.event(t,phase)
                release=(i,'idle' if phase=='render' else 'render') in order[:pos]
                if release:
                    remaining.remove(t)
                self.assertEqual(set(q.pending),remaining)
                self.assertEqual(d.reap(invalidated=True),int(release))
                self.assertEqual(len(d.maps),len(remaining))
                self.assertEqual(len(d.fences),len(remaining))
                with self.assertRaises(Refused):
                    q.event(t,phase)
            self.empty(d)

    def test_partial_failure_does_not_cancel_other_buffers(self):
        for fault in ('map','queue'):
            for idx in range(3):
                q,a,b,r,handles=setup(3)
                d=q.device
                live=[]
                for i,h in enumerate(handles):
                    if i==idx:
                        with self.assertRaises(Refused):
                            q.queue(a,h,b,r[i][2],1,fault=fault)
                    else:
                        live.append(q.queue(a,h,b,r[i][2],1))
                self.assertEqual(set(q.pending),set(live))
                self.assertEqual(len(d.fences),2)
                for h in handles:
                    d.close(a,h)
                self.assertEqual(d.reap(invalidated=True),1)
                for t in reversed(live):
                    q.event(t,'idle')
                    self.assertEqual(d.reap(invalidated=True),0)
                    q.event(t,'render')
                    self.assertEqual(d.reap(invalidated=True),1)
                self.empty(d)
