"""TL65/66. Script independent packet counters on the TL64 real worker.
No external calls. Synthetic OS, APs and monotonic clock. No wall-speed claims.
"""
import contextlib, itertools, json, os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from boot64 import (cold,A,B,C,D,dispatch,live,storage,priv,controller,manager,
                    enabled,settle,check,axio,row,reopen,label,patch)

@contextlib.contextmanager
def flow(net=A,*,rejected=(),ack=6,carrier=0,busy=0,dad=0,auto=True,alter=None):
    """Emit a NAK/invalid response at each specified point, and at most one good ACK."""
    with cold(net,addr='?',delay=ack,auto=auto) as b:
        now=b.now
        b.zero=None
        b.records=[]
        b.n=0
        def status(*args):
            s=now(*args)
            if s.get('epoch')!=1 or 'start' in b.steps or s.get('rcs',{}).get('dhcp')!=0:
                return s
            if b.zero is None:b.zero=b.t
            t=round(b.t-b.zero,6)
            bad=sum(t>=when for when in rejected)
            good=int('ACK' in b.steps)
            phase='BOUND' if good else 'REQUESTING' if t>=4 else 'SELECTING' if t>=2 else 'INIT_REBOOT'
            sent=2+int(t>=2)+int(t>=4)+max(0,bad-1)
            s.update(lease=phase,dhcp_sent=sent,dhcp_recv=bad+good,dhcp_bad=bad,
                     primary=False,client_busy=t<busy,carrier=t>=carrier,interface_up=True,
                     tentative=t<dad,duplicate_flag=False)
            if alter:alter(b,t,s)
            b.n+=1
            r=(s['lease'],s['dhcp_sent'],s['dhcp_recv'],s['dhcp_bad'],
               s['client_busy'],s['carrier'],s['tentative'])
            if not b.records or b.records[-1][1]!=r:b.records.append((t,r))
            return s
        b.now=status
        yield b

def poll(b,seconds=4):
    for _ in range(seconds//2):
        b.tick(2)
        dispatch(b,'poll')

def no_side_effects(b,good=False):
    assert b.steps==(['wpa','ACK'] if good else ['wpa']),(b.steps,b.records)
    assert not any(n in ('dhcp','renew','radio_on','radio_off','repair','drain','leave','open') for n,*_ in b.calls)
    for k,s,_ in b.events:
        if k=='ready':
            assert good and s['dhcp_recv']>s['dhcp_bad'] and not s['client_busy']
            assert s['carrier'] and not s['tentative'] and s['lease']=='BOUND'
            assert s['ack_match'] and s['route'] and s['port_valid']

class Answers(unittest.TestCase):
    def test_multiple_rejections(self):
        for plan in ((0,),(.5,),(0,1.2,2.4),(0,.5,1.25,4)):
            with self.subTest(plan=plan),flow(rejected=plan) as b:
                dispatch(b,'poll')
                self.assertTrue(live(b,A),b.records)
                self.assertEqual(b.c.pending_lease['client']['bad'],len(plan))
                no_side_effects(b,True)
                reopen(b)
                self.assertTrue(live(b,A))
                self.assertEqual(b.steps,['wpa','ACK'])

    def test_nak_without_ack(self):
        for plan in ((0,),(1,),(0,.75,2)):
            with self.subTest(plan=plan),flow(rejected=plan,ack=None) as b:
                dispatch(b,'poll')
                poll(b,36)
                self.assertFalse(live(b,A))
                self.assertFalse((b.c.pending_lease or {}).get('confirmed'))
                no_side_effects(b)

    def test_false_bounds(self):
        for fault in ('rejected_only','unknown','mismatch','rc','no_xid','route','other','offlink',
                      'duplicate','bad_count','multi','counter_back','takeover','different_run'):
            def change(b,t,s):
                if t>=6:
                    edits={'rejected_only':dict(dhcp_recv=2),'unknown':dict(client_attached=None),
                         'mismatch':dict(ack_address_match=False),'rc':dict(ack_rc=1),'no_xid':dict(ack_id=''),
                         'route':dict(ack_match=False),'other':dict(other_default=True),
                         'offlink':dict(onlink=False),'duplicate':dict(duplicate_flag=True),
                         'bad_count':dict(dhcp_bad=2**32),'multi':dict(gateways=[s['gateway'],'192.0.2.2']),
                         'counter_back':dict(dhcp_sent=2),'takeover':dict(agent_id='new'),
                         'different_run':dict(started_ns=12)}
                    s.update(edits[fault])
            with self.subTest(fault=fault),flow(rejected=(.4,1),alter=change) as b:
                dispatch(b,'poll')
                poll(b,12)
                self.assertFalse(live(b,A))
                self.assertFalse((b.c.pending_lease or {}).get('confirmed'))
                self.assertEqual(b.steps,['wpa','ACK'])
                self.assertFalse(any(k=='ready' for k,*_ in b.events))

    def test_old_transaction(self):
        for same in (True,False):
            def change(b,t,s):
                if 1<=t<6:
                    s.update(lease='BOUND',ip=True,route=True,address='192.0.2.17',gateway='192.0.2.1',
                             gateways=['192.0.2.1'],onlink=True,ack_match=True,ack_id='cached',ack_rc=0,
                             ack_address_match=True,lease_id='last-boot',ack_router=True)
                if t>=6 and same:s['ack_id']='cached'
            with self.subTest(same=same),flow(rejected=(.4,),alter=change) as b:
                dispatch(b,'poll')
                self.assertEqual(live(b,A),not same,b.records)
                self.assertEqual(b.steps,['wpa','ACK'])
                self.assertFalse(any(k=='ready' and s['ack_id']=='cached' for k,s,_ in b.events))

if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and os.geteuid()
    unittest.main(argv=[sys.argv[0]],verbosity=2)
