import unittest
from dataclasses import replace
from panel import describe
from test_witness import artificial,fixture
from recovery import Backup,Journal,RESTORE


def setup():
    return Journal(describe(fixture(artificial(),256)),Backup(
        (1200,1920),(1920,1200),4800,32,8192,3021,
        'db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720'))


def resume(j,k,step):
    value={'brightness_verified':j.original.duty,'gop_verified':j.original}.get(step,True)
    j.proof(k,step,value)


class Restore(unittest.TestCase):
    def test_incomplete_rollback(self):
        for fault in range(len(RESTORE)):
            j=setup()
            k=j.begin()
            j.stop(k)
            for s in RESTORE[:fault]:
                resume(j,k,s)
            with self.assertRaises(ValueError):
                j.proof(k,RESTORE[fault],False)
            self.assertTrue(j.held)
            self.assertEqual(j.steps,RESTORE[:fault])
            with self.assertRaises(ValueError):
                j.begin()
            with self.assertRaises(ValueError):
                resume(j,k,RESTORE[(fault+1)%len(RESTORE)])
            for s in RESTORE[fault:]:
                resume(j,k,s)
            self.assertFalse(j.held)
            self.assertEqual(j.state,'fallback')

    def test_power_cycle_evidence(self):
        j=setup()
        for i in range(100):
            k=j.begin()
            duty=j.request(k,i*650)
            self.assertEqual(j.applied,j.original.duty)
            with self.assertRaises(ValueError):
                j.request(k,1)
            j.observed(k,8192,duty)
            self.assertEqual(j.applied,duty)
            j.stop(k)
            for s in RESTORE:
                resume(j,k,s)
            self.assertEqual(j.applied,j.original.duty)
            with self.assertRaises(ValueError):
                j.request(k,1)

    def test_lost_readback(self):
        for period,duty in [(8191,0),(8192,2),(8192,False)]:
            j=setup()
            k=j.begin()
            j.request(k,0)
            with self.assertRaises(ValueError):
                j.observed(k,period,duty)
            self.assertTrue(j.held)
            self.assertEqual((j.state,j.applied),('retained',3021))
            with self.assertRaises(ValueError):
                j.request(k,0)

    def test_wrong_gop_or_previous_generation(self):
        j=setup()
        old=j.begin()
        j.stop(old)
        for s in RESTORE:
            resume(j,old,s)
        k=j.begin()
        j.stop(k)
        for s in RESTORE[:3]:
            resume(j,k,s)
        for field in [dict(pitch=7680),dict(bpp=24),dict(fallback_sha256='0'*64)]:
            with self.assertRaises(ValueError):
                j.proof(k,'gop_verified',replace(j.original,**field))
        with self.assertRaises(ValueError):
            j.proof(old,'gop_verified',j.original)
        self.assertTrue(j.held)

    def test_retained_until_present_reap(self):
        from test_present import setup as client
        for outcome in ('idle','error','timeout'):
            q,a,b,r,(bo,)=client()
            saved=setup()
            j=Journal(saved.profile,saved.original,session=q)
            k=j.begin()
            t=q.queue(a,bo,b,r[0][2],1)
            q.device.exit_process(a[0])
            q.device.exit_process(b[0])
            j.stop(k)
            for s in RESTORE[:2]:
                resume(j,k,s)
            q.event(t,'render')
            with self.assertRaises(ValueError):
                resume(j,k,RESTORE[2])
            if outcome=='timeout':
                q.device.timeout()
            else:
                q.event(t,outcome)
            if outcome!='idle':
                with self.assertRaises(ValueError):
                    resume(j,k,RESTORE[2])
                q.recovery(renderer_stopped=True,scanout_stopped=True,invalidated=True)
            with self.assertRaises(ValueError):
                resume(j,k,RESTORE[2])
            self.assertTrue(j.held)
            self.assertEqual(q.device.reap(invalidated=True),1)
            for s in RESTORE[2:]:
                resume(j,k,s)
            self.assertFalse(j.held)

    def test_new_buffer_after_invalidation(self):
        from test_present import setup as client
        from batch import prepare
        from test_batch import fixture
        from present import Present
        d,a,r=fixture()
        q=Present(d)
        saved=setup()
        j=Journal(saved.profile,saved.original,session=q)
        k=j.begin()
        j.stop(k)
        for s in RESTORE[:-1]:
            resume(j,k,s)
        bo,=prepare(q.device,a,r[:1])
        with self.assertRaises(ValueError):
            resume(j,k,RESTORE[-1])
        self.assertTrue(j.held)
        q.device.close(a,bo)
        self.assertEqual(q.device.reap(invalidated=True),1)
        self.assertEqual(j.steps,())
        with self.assertRaises(ValueError):
            resume(j,k,RESTORE[-1])
        for s in RESTORE:
            resume(j,k,s)
        self.assertFalse(j.held)

    def test_activity_between_proofs(self):
        from batch import prepare
        from test_batch import fixture
        from present import Present
        for cut in range(3,len(RESTORE)):
            for action in ('reaped','recovered','replaced'):
                with self.subTest(cut=cut,action=action):
                    d,a,r=fixture()
                    q=Present(d)
                    saved=setup()
                    j=Journal(saved.profile,saved.original,session=q)
                    k=j.begin()
                    j.stop(k)
                    for step in RESTORE[:cut]:
                        resume(j,k,step)
                    if action=='reaped':
                        bo,=prepare(d,a,r[:1])
                        d.close(a,bo)
                        self.assertEqual(d.reap(invalidated=True),1)
                    elif action=='recovered':
                        d.timeout()
                        q.recovery(renderer_stopped=True,scanout_stopped=True,invalidated=True)
                    else:
                        q.device=fixture()[0]
                    with self.assertRaises(ValueError):
                        resume(j,k,RESTORE[cut])
                    self.assertTrue(j.held)
                    self.assertEqual(j.steps,())
                    if action=='replaced':
                        with self.assertRaises(ValueError):
                            resume(j,k,RESTORE[0])
                    else:
                        for step in RESTORE:
                            resume(j,k,step)
                        self.assertFalse(j.held)
