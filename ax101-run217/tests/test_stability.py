"""RC3 synthetic transitions through production Manager, helper, Watch and storage."""
from fixtures import Sim,A,B,C,D,E,ap,row,manager,storage
from test_rc2 import live
import tempfile,unittest
from unittest.mock import patch,Mock
import priv,reach,survey,telemetry

class Stability(unittest.TestCase):
    def setup_sim(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        s=Sim(d.name)
        s.c.settings.set('external',False)
        s.s=live(None,ip=False,route=False)
        def call(name,**kw):
            old=s.s.get('epoch',0)
            r=s.call(name,**kw)
            if name in ('radio_off','radio_on'):
                off=name=='radio_off'
                s.s=live(None,old,ip=False,route=False,running=False,
                         survey=dict(disabled=off,device_running=False))
            if name in ('wpa','open') and kw['net'] not in s.rejected:
                s.s=live(kw['net'],old+1,port_valid=True)
            return r
        s.c.call=call
        return s

    def test_on_is_not_loss(self):
        s=self.setup_sim()
        s.aps=[row(A),row(D)]
        for _ in range(25):
            s.run('power_on')
            self.assertEqual(s.events[-1][0],'ready')
            s.run('power_off')
        self.assertEqual(s.ops('wpa'),[A]*25)
        self.assertFalse(any(k=='lost' for k,v in s.logs))

    def test_intentional_switch_is_not_loss(self):
        s=self.setup_sim()
        s.run()
        s.c.aps=[row(A),row(B)]
        s.rejected=[B]
        initial=s.c.call
        def call(n,**kw):
            if n=='wpa':
                s.s=live(None,ip=False,route=False)
            return initial(n,**kw)
        s.c.call=call
        s.run('join',B)
        self.assertFalse(any(k=='lost' for k,v in s.logs))

    def test_real_loss_other_protected(self):
        s=self.setup_sim()
        s.aps=[row(A)]
        s.run()
        s.s=live(None,ip=False,route=False)
        s.aps=[row(D,'excellent'),row(B)]
        s.run()
        self.assertEqual(s.ops('wpa'),[A,B])
        self.assertEqual(sum(k=='lost' for k,v in s.logs),1)
        self.assertFalse(s.ops('open'))

    def test_driver_diag(self):
        value="146-3-0-0-5-3-2-1-123"
        a=survey.admission(lambda _:value)
        self.assertEqual(a['mgt_expired'],3)
        self.assertFalse(a['port_valid'])
        self.assertEqual(telemetry.clean(dict(event='sample',**a))['mlme'],3)
        for v in (value+'-1',value[:-3]+'4294967296',value.replace('-3-0','-3-1'),value[1:]):
            with self.assertRaises(ValueError):
                survey.admission(lambda _:v)

    def test_no_open_entry(self):
        s=self.setup_sim()
        s.c.connect(s.c.seq,s.s,D,auto=True)
        self.assertFalse(s.muts())
        with patch.object(priv,'snapshot',return_value=s.s):
            prop=Mock(return_value=0)
            for args in ({},{'auto':True},{'auto':0},{'auto':False,'pmk':'x'}):
                self.assertNotEqual(priv.perform('open',dict(net=D,**args),prop=prop)['rc'],0)
            prop.assert_not_called()
            self.assertEqual(priv.perform('open',dict(net=D,auto=False),prop=prop)['rc'],0)

if __name__=='__main__':
    unittest.main()
