"""TL39–42 with real GTK3 controls, Xorg, GLib and production threads."""
from fixtures import D,storage
import unittest,sys,time,os,threading
from pathlib import Path
from unittest.mock import patch
import tray,widgets,reach,test_rc4
from gi.repository import Gtk,GLib,Gdk

out=Path(sys.argv[1])
def fatal(*args):
    sys.__excepthook__(*args)
    os._exit(51)
sys.excepthook=fatal

def drain():
    while Gtk.events_pending():
        Gtk.main_iteration()
def until(ok):
    deadline=time.monotonic()+7
    while not ok():
        if time.monotonic()>deadline:
            raise TimeoutError('GTK worker')
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)
    drain()
def shot(name):
    until(lambda:v.window.get_mapped())
    drawn=threading.Event()
    GLib.timeout_add(180,lambda:drawn.set() or False)
    until(drawn.is_set)
    w,h=v.window.get_size()
    pix=Gdk.pixbuf_get_from_window(v.window.get_window(),0,0,w,h)
    pix.savev(str(out/('tl42-'+name+'.png')),'png',[],[])
    print('GTK_TL42',name,w,h,flush=True)

case=unittest.TestCase()
s=test_rc4.Consent.sim(case,True)
c=s.c
ui=tray.Tray(s.home,c.log,manager=lambda *_:c)
c.notify=ui.enqueue
v=ui.views
c.settings.set('notify',False)
c.settings.set('external',True)
c.watch.probe=lambda snap:dict(probe='internet')
c.work(0,'check',())
until(lambda:not c.watch.out.empty())
c.publish(0,'status',s.s)
drain()
def positive():
    return v.probe_note.get_style_context().has_class('positive')
assert positive() and v.probe_note.get_text()==tray.TEXT['internet']
assert v.settings['switch'].get_tooltip_text()==widgets.SWITCH_HINT
assert v.settings['external'].get_tooltip_text()==widgets.PROBE_HINT
v.tabs.set_current_page(3)
v.window.show_all()
shot('verified')
c.watch.probe=lambda snap:dict(probe='internet',first='internet',last='unknown',count=2,
    service_ok=1,web_ok=1,attempted=3,passed=2,failed=1,probe_skipped=1)
c.work(0,'check',())
until(lambda:not c.watch.out.empty())
c.publish(0,'status',s.s)
drain()
assert positive() and 'Службы 204 — 1 из 2' in v.probe_note.get_text()
assert 'Обычные сайты HTTPS — 1 из 1' in v.probe_note.get_text()
shot('rc5-mixed')
c.watch.probe=lambda snap:dict(probe='internet')
s.tick(reach.MAX_AGE+1)
v.check_age()
assert not positive() and 'Проверено' not in ui.icon.get_tooltip_text()
c.work(0,'check',())
until(lambda:not c.watch.out.empty())
c.publish(0,'status',s.s)
drain()
assert positive()
v.probe.clicked()
drain()
assert c.pending==('check',())
assert not positive() and 'Проверка' in v.probe_note.get_text(),v.probe_note.get_text()
assert 'Проверено' not in ui.icon.get_tooltip_text()
shot('manual')
s.tick(reach.MAX_AGE+2)
c.watch.probe=lambda snap:dict(probe='tls_error')
c.thread.start()
gate,go=threading.Event(),threading.Event()
try:
    until(lambda:'TLS' in v.probe_note.get_text())
    assert not positive() and v.probe_note.get_style_context().has_class('problem')
    assert all(not p.card[0][1].get_style_context().has_class('positive') for p in v.pages)
    assert 'TLS' in ui.icon.get_tooltip_text()
    shot('tls')
    v.tabs.set_current_page(1)
    v.known.list.select_row(v.known.rows[tuple(D)])
    assert v.user_auto.get_active()
    original=storage.write
    def slow(path,*a,**kw):
        if path.suffix=='.open':
            gate.set()
            if not go.wait(7):
                raise TimeoutError('write gate')
        return original(path,*a,**kw)
    with patch.object(storage,'write',slow):
        v.user_auto.set_active(False)
        until(gate.is_set)
        v.priority.set_value(8)
        v.user_auto.set_active(True)
        v.user_auto.set_active(False)
        v.render()
        assert not v.user_auto.get_active() and v.priority.get_value_as_int()==8
        assert 'Сохраняем' in v.profile_hint.get_text()
        shot('pending')
        go.set()
        until(lambda:c.ack>=4 and v.info.get('policy_rev',0)>=4)
    assert c.settings.profile(D)==(False,8)
    assert 'сохранены' in v.profile_hint.get_text()
    shot('saved')
    with patch.object(storage,'write',side_effect=PermissionError()):
        v.user_auto.set_active(True)
        until(lambda:c.ack>=5 and v.info.get('policy_rev',0)>=5)
    assert not v.user_auto.get_active() and not s.p.granted(s.aps)
    assert 'не подтверждена' in v.profile_hint.get_text()
    assert v.profile_hint.get_style_context().has_class('problem')
    shot('denied')
    v.user_auto.set_active(True)
    until(lambda:c.ack>=6 and v.info.get('policy_rev',0)>=6)
    assert c.settings.profile(D)==(True,8)
    v.user_auto.set_active(False)
    v.pages[1].switch.set_active(False)
    until(lambda:c.power_confirmed and not v.prefs['enabled'])
    assert not positive() and tray.TEXT['internet']!=v.probe_note.get_text()
    assert not s.p.granted(s.aps)
    print('GTK_TL42_REAL_CONTROLS=PASS',os.getenv('GTK_THEME'))
finally:
    go.set()
    c.close()
    c.thread.join(8)
    assert not c.thread.is_alive()
    ui.icon.set_visible(False)
    v.window.destroy()
    case.doCleanups()
