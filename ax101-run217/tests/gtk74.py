"""Actual GTK3 settings, panels and tray. No native device calls."""
import os,pathlib,sys,time
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot64 import cold,dispatch,A,ready
import tray
from widgets import Gtk,pause_text
assert __debug__ and os.geteuid()
def die(*exc):
    sys.__excepthook__(*exc)
    os._exit(51)
sys.excepthook=die

def run(dark,enable):
    Gtk.Settings.get_default().set_property('gtk-application-prefer-dark-theme',dark)
    with cold(addr='?') as b:
        m=b.c
        m.settings.set('notify',False)
        b.p.manual(True)
        def factory(profiles,notify,log):
            m.notify=notify
            return m
        t=tray.Tray(b.home,m.log,manager=factory)
        v=t.views
        def settle(wanted):
            deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                while Gtk.events_pending():Gtk.main_iteration()
                if not m.policy_busy() and not m.active and not m.pending and wanted():return
                time.sleep(.01)
            raise AssertionError((v.key,b.steps,m.prefs['auto'],v.auto_status.get_text()))
        dispatch(b,'scan')
        v.full(2)
        settle(lambda:v.auto_resume.get_mapped() and v.can())
        assert not b.steps
        for on in ([False,True] if enable else [False]):
            v.settings['auto'].set_active(on)
            settle(lambda:v.prefs.get('auto')==on and m.prefs['auto']==on and v.auto_resume.is_sensitive())
            caption='Возобновить автоподключение' if on else 'Снять ручную паузу'
            text=pause_text(v.info)
            assert 'Ручная пауза' in text and ('включено' if on else 'выключено') in text
            assert text==v.auto_status.get_text() and text in t.icon.get_tooltip_text()
            assert b.p.manual() and not b.steps
            assert v.auto_resume.get_mapped() and v.auto_resume.get_label()==caption
            assert all(p.resume.get_visible() and p.resume.get_label()==caption and text in p.note.get_text() for p in v.pages)
        v.auto_resume.clicked()
        settle(lambda:not b.p.manual() and not v.auto_resume.get_visible())
        assert m.prefs['auto']==enable and all(not p.resume.get_visible() for p in v.pages)
        assert 'Ручная пауза' not in t.icon.get_tooltip_text()
        if enable:
            ready(b,A)
            assert b.steps==['wpa','ACK']
        else:
            assert not b.steps and 'выключено' in v.auto_status.get_text()
        t.icon.set_visible(False)
        v.panel.hide()
        v.window.hide()
        print('GTK74',dark,enable,b.steps,'PASS',flush=True)
for dark in (True,False):
    for enable in (False,True):run(dark,enable)
print('GTK74=PASS 4')
