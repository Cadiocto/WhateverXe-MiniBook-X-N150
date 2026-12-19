"""Preserve an accepted client, never infer route ownership from a running agent."""
import tempfile,unittest
from unittest.mock import patch
from test_tl53 import Pending,fresh_list
from test_rc5 import A,B,C,manager,port
import storage,priv,axio

class Route(unittest.TestCase):
    def make(self):
        h=tempfile.TemporaryDirectory()
        self.addCleanup(h.cleanup)
        gate=patch('reach.threading.Thread.start')
        gate.start()
        self.addCleanup(gate.stop)
        b=Pending(h.name)
        self.addCleanup(lambda:b.c.close())
        b.c.boot='d'*12
        b.c.record(0,b.s,True,True)
        b.c.settings.set('external',False)
        b.run('join',C)
        self.assertTrue(manager.ready(b.c.sample(0)))
        self.assertEqual(b.steps,['drop','wpa','cache','start','ACK'])
        return b

    def missing(self,b):
        b.s.update(gateway='',gateways=[],route=False,ack_match=False)
        self.assertFalse(manager.ready(b.c.sample(0)))
        fresh_list(b)

    def test_restart_after_confirmation(self):
        b=self.make()
        self.assertTrue(storage.load_guard(b.c.guard_path)['confirmed'])
        b.c.close()
        b.new()
        b.c.boot='d'*12
        self.missing(b)
        b.run('join',A)
        self.assertTrue(manager.ready(b.events[-1][1]))
        self.assertEqual(b.ops('wpa'),[C,A])

    def test_owner_lost_then_identical(self):
        for x in (dict(agent_id='different'),dict(managed=True),dict(config='static'),
                  dict(client_attached=False),dict(dhcp_sent=0),dict(primary=True)):
            b=self.make()
            old=b.s.copy()
            b.s.update(x)
            b.c.sample(0)
            b.s=old
            self.missing(b)
            b.run('renew')
            b.run('join',A)
            self.assertEqual(len(b.steps),5,x)

    def test_transient_read(self):
        for x in (dict(config='unknown',rcs={'routes':124,'dhcp':0}),
                  dict(managed=True,rcs={'nwam':124,'dhcp':0}),
                  dict(rcs={'dhcp':124},lease='UNKNOWN'),dict(agent_id='')):
            b=self.make()
            old=b.s.copy()
            b.s.update(x)
            self.assertFalse(manager.ready(b.c.sample(0)))
            b.s=old
            self.missing(b)
            b.run('renew')
            self.assertTrue(manager.ready(b.c.sample(0)),x)
            self.assertEqual(b.ops('wpa'),[C])

    def test_renewal_then_loss(self):
        b=self.make()
        b.s.update(lease='RENEWING',dhcp_sent=1,dhcp_recv=0)
        self.assertTrue(manager.ready(b.c.sample(0)))
        b.s.update(lease='BOUND',ack_id='new',lease_id='newlease',dhcp_recv=1)
        self.assertTrue(manager.ready(b.c.sample(0)))
        self.missing(b)
        b.run('join',B)
        self.assertEqual(b.ops('wpa'),[C,B])
        self.assertTrue(manager.ready(b.events[-1][1]))

    def test_other_xid_before_route_restored(self):
        b=self.make()
        self.missing(b)
        b.s.update(ack_id='unrelated')
        b.run('join',A)
        self.assertEqual(len(b.steps),5)

    def test_disagree_or_multiple_routes(self):
        for routes,expected in [(['198.51.100.1'],False),(['198.51.100.2'],True),
                           (['198.51.100.1','198.51.100.2'],False),([],False)]:
            s=dict(port(C,2),gateways=routes,gateway=routes[0] if routes else '')
            items=iter(('42',s['address'],'198.51.100.1','0.0.0.0/0:198.51.100.2','','42'))
            s.update(priv.ack_fields(s,lambda *a:(0,next(items)),[]))
            self.assertEqual(s['ack_match'],expected)
            if len(routes)>1:self.assertFalse(priv.controllable(s))

if __name__=='__main__':unittest.main(verbosity=2)
