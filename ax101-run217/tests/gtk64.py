"""Real GTK3 switch and explicit resume. No actual power or DHCP calls."""
import sys,pathlib,os
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot64 import cold,dispatch,A,ready
import tray
from widgets import Gtk,describe
assert os.geteuid() and __debug__
def die(*exc):
    sys.__excepthook__(*exc)
    os._exit(51)
sys.excepthook=die

def exercise(dark):
    Gtk.Settings.get_default().set_property('gtk-application-prefer-dark-theme',dark)
    with cold(addr='?') as b:
        m=b.c
        m.settings.set('notify',False)
        def factory(profiles,notify,log):
            m.notify=notify
            return m
        def flush():
            with m.cv:assert m.cv.wait_for(lambda:m.active is None and m.pending is None,5)
            while Gtk.events_pending():Gtk.main_iteration()
        call=m.call
        off=[]
        def refusal(n,**kw):
            if n=='radio_off':
                off.append(1)
                return dict(rc=16)
            return call(n,**kw)
        m.call=refusal
        t=tray.Tray(b.home,m.log,manager=factory)
        v=t.views
        dispatch(b,'scan')
        flush()
        page=v.pages[0]
        assert v.can() and m.fresh(A) and not b.steps,(v.can(),m.fresh(A),b.steps,v.key)
        page.switch.emit('state-set',False)
        flush()
        assert not v.on() and not m.power_confirmed and off==[1]
        assert page.resume.get_sensitive() and page.resume.get_label()=='Отменить выключение'
        for _ in range(3):
            b.tick(2)
            dispatch(b,'poll')
            flush()
            assert not v.on() and not m.power_confirmed and not b.steps
            assert describe(v.state,v.key,v.info)=='Выключение не подтверждено'
        assert sum(k=='notify' and e.get('phase')=='power_failed' for k,e in b.logs)==1
        page.resume.clicked()
        flush()
        ready(b,A)
        assert v.on() and v.can() and v.state['net']==A and b.steps==['wpa','ACK']
        assert off==[1] and not m.prefs['switch']
        t.icon.set_visible(False)
        v.panel.hide()
        v.window.hide()
        print('GTK64',dark,'cold scan, failed OFF, single notify, ON to BOUND PASS',flush=True)
with cold(addr='?') as b:
    dispatch(b,'refresh')
    ready(b,A)
    assert b.steps==['wpa','ACK']
for dark in (True,False):exercise(dark)
print('GTK64=PASS 2')
