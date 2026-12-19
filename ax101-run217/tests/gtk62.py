"""Gtk3 row and button events -> Views.send -> Manager.worker -> Tray.apply."""
import sys,os,time,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths62 import scene,prepare,dispatch,live,private,K,A,B,C,U,M,Q
import tray
from widgets import Gtk,GLib
def die(*exc):
    sys.__excepthook__(*exc)
    os._exit(51)
sys.excepthook=die

def children(w):
    yield w
    if isinstance(w,Gtk.Container):
        for x in w.get_children():yield from children(x)
def flush(b):
    with b.c.cv:
        assert b.c.cv.wait_for(lambda:b.c.active is None and b.c.pending is None,5)
    while Gtk.events_pending():Gtk.main_iteration()
def select(table,n):
    r=next(r for r in table.list.get_children() if r.net==n)
    table.list.select_row(r)
    assert table.chosen==n
    return r
def exercise(kind):
    with scene(worker=True) as b:
        n=prepare(b,kind)
        b.c.settings.set('notify',False)
        def factory(profiles,notify,log):
            b.c.notify=notify
            return b.c
        t=tray.Tray(b.home,b.c.log,manager=factory)
        v=t.views
        dispatch(b,'scan')
        flush(b)
        assert v.can() and v.state['net']==A
        page=v.pages[0].networks
        def submit(cancel):
            def type_password():
                d=v.dialog
                assert d and d.get_visible()
                entry=next(w for w in children(d) if isinstance(w,Gtk.Entry))
                box=next(w for w in children(d) if isinstance(w,Gtk.CheckButton) and 'Сохранить' in w.get_label())
                assert not entry.get_visibility()
                assert box.get_sensitive()==(kind=='once')
                if kind=='once':box.set_active(False)
                else:assert box.get_active()
                entry.set_text(K)
                d.response(Gtk.ResponseType.CANCEL if cancel else Gtk.ResponseType.OK)
                return False
            GLib.idle_add(type_password)
            if kind=='once':
                page.list.emit('row-activated',select(page,U))
            else:
                select(v.known,C)
                if kind=='second':assert set(map(tuple,v.info['choices'][tuple(M)]))=={tuple(C),tuple(Q)}
                assert v.known.available(C)==M and v.rekey.get_sensitive()
                v.rekey.clicked()
            flush(b)
            assert v.dialog is None
        submit(True)
        assert not b.steps and b.p.get(C)=='1'*64 and live(b,A)
        submit(False)
        assert live(b,n) and v.state['net']==n and v.can(),(b.steps,v.key)
        private(b,kind)
        i=len(b.steps)
        page.list.emit('row-activated',select(page,B))
        flush(b)
        assert live(b,B) and v.state['net']==B and v.key=='ready'
        assert b.steps[i:]==['drop','wpa','cache','start','ACK']
        private(b,kind)
        t.icon.set_visible(False)
        v.panel.hide()
        v.window.hide()
        print('GTK62',kind,'cancel commit return PASS',flush=True)
for k in ('once','edit','second'):exercise(k)
print('GTK62=PASS 3')
