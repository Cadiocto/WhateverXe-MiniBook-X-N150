from dataclasses import replace
from struct import pack
import unittest
from dsi11 import Adapter,UP,DOWN,CHECKS
from test_lease10 import CORNERS,scene,Handover,Journal,setup,screen,regions,close,finish
from test_dsi10 import entries,fixture
from test_vbt import record,section


def data(slot=0,order=DOWN+UP,bad=None):
    def item(k):
        payload=b'\x02\x04'+pack('<I',100+k)+b'\0'
        return record(k,bad if bad is not None and k==3 else payload)
    rows=entries(slot)
    rows[4]=53,section(record(slot,b''.join(map(item,order))+b'\0'))
    return rows


def agree(a,q):
    a.reply(q,q.value)


def bound(owner='plane'):
    x=Adapter(fixture(data(),256))
    for k in x.chain.order:agree(x,x.discover())
    p,a,b,_=scene()
    h=Handover(Journal(x.chain.route.panel.profile,setup().original,session=p.queue),p)
    x.bind(h,screen,regions,(owner,),CORNERS)
    return x,a,b


class DSIAdapter(unittest.TestCase):
    def test_wire_vs_logical_order(self):
        for slot in range(6):
            a=Adapter(fixture(data(slot),256))
            self.assertEqual(tuple(k.code for k in a.plan),UP+DOWN)
            self.assertEqual(tuple(k.code for k in sorted(a.plan,key=lambda k:k.offset)),DOWN+UP)
            self.assertTrue(all(k.extent==12 and k.waits_us==(100+k.code,) for k in a.plan))
            self.assertFalse(a.chain.route.permitted)

    def test_conflict_and_unknown(self):
        for order in (UP,UP+DOWN+(3,),UP+DOWN+(9,)):
            with self.assertRaises(ValueError):Adapter(fixture(data(order=order),256))
        for bad in (b'\0',b'\2\4'+bytes(5),b'\1\1x\0',b'\2\4'+bytes([255])*4+b'\0'):
            with self.assertRaises(ValueError):Adapter(fixture(data(bad=bad),256))
        for index,pos,v in ((2,113,3),(2,257,0),(0,21,22),(3,3,0)):
            rows=data()
            rows[index][1][pos]=v
            with self.assertRaises(ValueError):Adapter(fixture(rows,256))

    def test_revoke_each_node(self):
        for n in range(3):
            x=Adapter(fixture(data(),256))
            for _ in range(n):agree(x,x.discover())
            old=x.discover()
            x.cancel()
            with self.assertRaises(ValueError):agree(x,old)
            self.assertEqual(len(x.chain.pending),n+1)
            for name in reversed(x.chain.order[:n+1]):
                q=x.reverse()
                self.assertEqual(q.value,name)
                with self.assertRaises(ValueError):x.reversed(q,False)
                with self.assertRaises(ValueError):x.reversed(q,True)
                x.reversed(x.reverse(),True)
            self.assertEqual(x.chain.state,'released')

    def test_revoke_adoption_or_sequence(self):
        for n in range(len(CHECKS)+9):
            x,a,b=bound()
            l=x.lease
            for i in range(n+1):
                q=x.observe() if i<len(CHECKS) else x.commit_delay((UP+DOWN)[i-len(CHECKS)])
                if i<n:agree(x,q)
            before=l.hand.journal.original
            x.cancel()
            self.assertTrue(l.hand.journal.held)
            with self.assertRaises(ValueError):agree(x,q)
            close(l,a,b)
            finish(l)
            self.assertEqual(l.owner,'restored in memory')
            self.assertIs(l.hand.journal.original,before)
            self.assertEqual(l.hand.journal.applied,before.duty)

    def test_pwm_readback_replay_and_restoration(self):
        for mode in ('plane','composition'):
            for fault in ('ok','stale','wrong','cancel'):
                x,a,b=bound(mode)
                for k in CHECKS:agree(x,x.observe())
                with self.assertRaises(ValueError):x.commit_delay(6)
                with self.assertRaises(ValueError):x.brightness(123)
                for k in UP:agree(x,x.commit_delay(k))
                first=x.brightness(21345)
                agree(x,first)
                q=x.brightness(21345)
                if fault=='wrong':
                    with self.assertRaises(ValueError):x.reply(q,(q.value[0],True))
                elif fault=='cancel':
                    x.cancel()
                    with self.assertRaises(ValueError):agree(x,q)
                else:
                    if fault=='stale':
                        for old in (first,replace(q)):
                            with self.assertRaises(ValueError):agree(x,old)
                    agree(x,q)
                    for k in DOWN:agree(x,x.commit_delay(k))
                    x.cancel()
                close(x.lease,a,b)
                finish(x.lease)
                j=x.lease.hand.journal
                self.assertEqual((j.held,j.applied),(False,j.original.duty))
