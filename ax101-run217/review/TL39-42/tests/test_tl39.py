"""AX101 RC4 review. Real GTK callbacks without a display and real Manager worker.
Usage: /usr/bin/python3 -B test_tl39.py /path/to/ax101-run217 -v
The simulated interface is provided by the candidate's tests. No radio or root.
"""
from pathlib import Path
import sys, time, unittest, threading
from types import SimpleNamespace
from unittest.mock import Mock,patch

ROOT=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'app')]
from test_rc4 import Consent
from fixtures import D,ap,row,storage
import widgets
from widgets import Views

class Review(unittest.TestCase):
    def exercise(self,mode,initial=True):
        s=Consent.sim(self,initial)
        c=s.c
        gate,go=threading.Event(),threading.Event()
        calls=[]
        backend=c.call
        def call(name,**data):
            if name=='status' and not gate.is_set():
                gate.set()
                if not go.wait(8):
                    raise TimeoutError('review gate')
            if name=='open':
                calls.append((data.get('auto'),data.get('net')==D,data.get('open_grant')==D))
            return backend(name,**data)
        c.call=call
        view=SimpleNamespace(request=c.submit,updating=False,power_wait=False,
                    known=SimpleNamespace(chosen=D),user_auto=Mock(),priority=Mock(),
                    parent=Mock(),render=Mock())
        view.priority.get_value_as_int.return_value=0
        def change(value):
            view.user_auto.get_active.return_value=value
            Views.change_profile(view)
        def pending():
            with c.cv:
                return c.pending[0] if c.pending else '-'
        def wait_idle():
            end=time.monotonic()+6
            while time.monotonic()<end:
                with c.cv:
                    if c.active is None and c.pending is None:
                        return
                time.sleep(.003)
            self.fail('worker timeout')
        c.thread.start()
        try:
            self.assertTrue(gate.wait(4))
            self.assertEqual(c.active[0],'poll')
            before=pending()
            if mode=='toggle':
                change(True)
                before=pending()
                change(False)
            elif mode.startswith('revoke'):
                change(False)
                before=pending()
            elif mode.startswith('forget'):
                with patch.object(widgets,'Gtk') as fake:
                    fake.MessageDialog.return_value.run.return_value=fake.ResponseType.YES
                    Views.confirm(view,D,True)
                before=pending()
            if mode.endswith('_off'):
                Views.switch(view,None,False)
            after=pending()
            go.set()
            wait_idle()
            if not mode.endswith('_off'):
                Views.switch(view,None,False)
                wait_idle()
            self.assertFalse(c.prefs['enabled'])
            saved=storage.Profiles(s.home)
            present=saved.displayed().get(D[1])==D
            allowed=saved.granted([row(D)]).get(D[1])==D
            if mode=='changed':
                s.aps=[row(ap(71,D[0],'none'))]
            view.power_wait=False
            Views.switch(view,None,True)
            wait_idle()
            self.assertTrue(c.prefs['enabled'])
            print('case=%s pending=%s->%s saved=%s allowed=%s after_on=%s' %
                  (mode,before,after,present,allowed,calls),flush=True)
            self.assertFalse(any(k=='failure' for k,_ in s.logs))
            self.assertEqual(calls,[(True,True,True)] if mode=='explicit' else [])
            self.assertEqual(allowed,mode in ('explicit','changed'))
            if mode.startswith('forget'):
                self.assertFalse(present)
        finally:
            go.set()
            c.close()
            c.thread.join(3)
            self.assertFalse(c.thread.is_alive())

    def test_control_default(self): self.exercise('default',False)
    def test_control_explicit(self): self.exercise('explicit')
    def test_control_changed_bssid(self): self.exercise('changed')
    def test_control_revoke(self): self.exercise('revoke')
    def test_control_forget(self): self.exercise('forget')
    def test_revoke_immediate_off(self): self.exercise('revoke_off')
    def test_forget_immediate_off(self): self.exercise('forget_off')
    def test_toggle_on_then_off(self): self.exercise('toggle',False)

if __name__=='__main__':
    unittest.main(defaultTest='Review')
