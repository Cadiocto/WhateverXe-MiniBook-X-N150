"""AX101 independent status and freshness regression checks.
Usage: /usr/bin/python3 -B test_tl40.py /path/to/ax101-run217 -v
No external network. Runs Manager, Watch, Tray.apply, Views.update/render.
Only the device backend, reachability responses and GUI surfaces are simulated.
"""
from pathlib import Path
from unittest.mock import Mock,patch
import unittest,time,sys
ROOT=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'app')]
from test_stability import Stability
from fixtures import A,B
import widgets,tray

class Review(unittest.TestCase):
    def setUp(self):
        s=self.s=Stability.setup_sim(self)
        s.run('scan')
        s.run('join',A)
        self.assertEqual(s.events[-1][0],'ready')
        s.c.settings.set('external',True)
        s.c.settings.set('notify',False)
        self.calls=[]
        self.answer='internet'
        def probe(snapshot):
            self.calls.append((snapshot['epoch'],self.answer))
            return dict(probe=self.answer,count=2,first=self.answer,last=self.answer)
        s.c.watch.probe=probe
        t=self.t=object.__new__(tray.Tray)
        t.ctrl=s.c
        t.icon=Mock()
        t.exiting=t.reporting=False
        t.message=''
        t.log=Mock()
        v=self.v=t.views=object.__new__(widgets.Views)
        v.owner=t
        v.pages=[]
        v.settings={}
        v.updating=False
        v.known=Mock(chosen=None)
        for name in ('user_auto','priority','connect_saved','rekey','forget','probe',
                     'profile_hint','renew','setting_note','version','probe_note'):
            setattr(v,name,Mock())
        v.reports=[Mock(),Mock()]
        pat=patch.object(widgets,'graphic',return_value=None)
        pat.start()
        self.addCleanup(pat.stop)
        self.prev=[]
        def deliver(g,k,st,extra):
            self.prev.append((k,extra.get('internet')))
            t.apply(g,k,st,extra)
        s.c.notify=deliver

    def wait_probe(self):
        t=time.monotonic()+3
        while self.s.c.watch.out.empty() and time.monotonic()<t:
            time.sleep(.002)
        self.assertFalse(self.s.c.watch.out.empty(),'no result from probe')
    def send(self):
        self.s.c.publish(self.s.c.seq,'status',self.s.s)
    def note(self):
        x=self.v.probe_note.set_text.call_args
        return x.args[0] if x else ''
    def show(self,tag):
        print('%s main=%r note=%r calls=%s events=%s' %
            (tag,widgets.describe(self.v.state,self.v.key,self.v.info),self.note(),
             self.calls,self.prev),flush=True)
    def green(self):
        self.s.run('check')
        self.wait_probe()
        self.send()
        self.assertEqual(self.prev[-1],('checked','internet'))
        self.assertEqual(self.note(),tray.TEXT['internet'])
    def test_control_new_manual_failure(self):
        self.green()
        self.answer='dns_down'
        self.s.run('join',B)
        self.wait_probe()
        self.send()
        self.s.run('check')
        self.wait_probe()
        self.send()
        self.show('manual B')
        self.assertEqual(self.prev[-1],('checked','dns_down'))
        self.assertNotEqual(self.note(),tray.TEXT['internet'])
    def test_switch_automatic_failure(self):
        self.green()
        self.answer='dns_down'
        self.s.run('join',B)
        self.wait_probe()
        self.send()
        self.show('automatic B')
        self.assertEqual(self.v.info['internet'],'dns_down')
        self.assertNotEqual(self.note(),tray.TEXT['internet'])
    def test_power_off(self):
        self.green()
        self.s.run('power_off')
        self.show('power off')
        self.assertFalse(self.v.prefs['enabled'])
        self.assertNotEqual(self.note(),tray.TEXT['internet'])
    def test_waiting_for_new_manual_result(self):
        self.green()
        self.answer='dns_down'
        self.s.run('check')
        self.wait_probe()
        self.show('manual A pending')
        self.assertEqual(self.v.info['internet'],'checking')
        self.assertNotEqual(self.note(),tray.TEXT['internet'])
    def test_no_preclick_result_as_manual_success(self):
        self.send()
        self.wait_probe()
        self.s.tick(.5)
        self.answer='dns_down'
        self.s.run('check')
        self.show('queued background result on manual click')
        self.assertNotIn(('checked','internet'),self.prev)
        for i in range(3):
            if ('checked','dns_down') in self.prev:
                break
            self.wait_probe()
            self.send()
        self.assertEqual(self.prev[-1],('checked','dns_down'))

if __name__=='__main__':
    unittest.main(defaultTest='Review')
