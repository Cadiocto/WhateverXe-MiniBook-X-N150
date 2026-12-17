"""Real Gtk buttons, switches, GUI callbacks, serial Manager thread. Only Wi-Fi and time are scripted."""
import sys,time,tempfile,os
from pathlib import Path
from fixtures import Sim,A,state,row,desktop,telemetry
import tray
from widgets import Gtk,Gdk

out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
def fail(*exc):
    sys.__excepthook__(*exc)
    os._exit(55)
sys.excepthook=fail

def pump(dt=.11):
    end=time.monotonic()+dt
    while time.monotonic()<end:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(.002)

def settle(*keys):
    for i in range(160):
        pump(.013)
        with c.cv:
            done=not c.pending and not c.active
        if done and v.key in keys:
            pump()
            return
    raise AssertionError((keys,v.key,u.message,c.pending is None,c.active is None))
def snap(win,name):
    pump(.15)
    w,h=win.get_size()
    pix=Gdk.pixbuf_get_from_window(win.get_window(),0,0,w,h)
    pix.savev(str(out/(name+'.png')),'png',[],[])
    print(name,w,h,flush=True)

with tempfile.TemporaryDirectory() as td:
    h=Path(td)
    auto=h/desktop.AUTO
    auto.parent.mkdir(parents=True)
    auto.write_text(desktop.entry(True))
    s=Sim(h)
    s.aps=[]
    s.p.manual(False)
    u=tray.Tray(h,telemetry.Journal(h/'jour',boot=('a'*12,1)))
    v=u.views
    c=u.ctrl
    c.call=s.call
    c.clock=lambda:s.t
    c.pause=s.tick
    c.smf_due=1e11
    c.smf='online'
    c.prefs['notify']=False
    compact,full=v.pages
    v.full()
    c.thread.start()
    try:
        settle('scanned')
        assert not full.resume.get_visible()
        s.aps=[row(A,'excellent',2)]
        full.refresh.clicked()
        settle('scanned')
        full.networks.list.select_row(full.networks.rows[tuple(A)])
        assert full.join.is_sensitive()
        s.rejected=[A]
        full.join.clicked()
        settle('auth_timeout')
        assert c.blocked and not s.p.manual()
        assert full.resume.get_mapped() and full.resume.is_sensitive()
        assert 'Пауза' in full.note.get_text() and 'автоматически' in full.note.get_text()
        assert 'Пауза' in u.icon.get_tooltip_text()
        snap(v.window,'12-tl12-manager')
        v.popup((1300,0,24,24))
        settle('status','scanned')
        assert compact.resume.get_mapped() and compact.resume.is_sensitive()
        assert 'Пауза' in compact.note.get_text()
        snap(v.panel,'13-tl12-retry')
        assert s.ops('wpa')==[A]
        s.rejected=[]
        compact.resume.clicked()
        settle('ready')
        assert s.ops('wpa')==[A,A] and not c.blocked
        assert all(not p.resume.get_visible() for p in v.pages)
        assert s.s['net']==A and 'Пауза' not in u.icon.get_tooltip_text()
        print('TL12 real GTK failure -> visible resume on both pages -> click -> ready PASS')
        compact.leave.clicked()
        settle('off')
        assert s.p.manual() and compact.resume.is_sensitive()
        assert 'Ручная пауза' in compact.note.get_text()
        snap(v.panel,'14-tl12-manual')
        v.full(2)
        settle('status','scanned')
        w=v.settings['auto']
        for val in (False,True):
            assert w.is_sensitive()
            w.set_active(val)
            settle('status')
            assert c.prefs['auto']==val and s.p.manual()
        s.tick(120)
        c.submit('poll')
        settle('status','scanned')
        assert s.ops('wpa')==[A,A] and s.s['net'] is None
        v.full()
        settle('status','scanned')
        assert full.resume.get_mapped() and full.resume.is_sensitive()
        full.resume.clicked()
        settle('ready')
        assert not s.p.manual() and s.ops('wpa')==[A]*3
        print('TL12 real GTK disconnect survives settings toggle, resume explicit PASS')
        # Make another manual request after genuine loss with the original profile.
        s.s=state()
        s.rejected=[A]
        s.tick(5)
        c.submit('poll')
        settle('status')
        full.networks.list.select_row(full.networks.rows[tuple(A)])
        assert full.join.is_sensitive()
        full.join.clicked()
        settle('auth_timeout')
        assert full.resume.is_sensitive() and full.resume.get_mapped()
        v.full(2)
        settle('status','scanned')
        for val in (False,True):
            w.set_active(val)
            settle('status')
            assert c.prefs['auto']==val
        assert not c.blocked and not full.resume.get_visible()
        s.rejected=[]
        s.tick(5);c.submit('poll')
        settle('ready')
        assert s.s['net']==A
        print('TL12 real GTK auto switch clears only failed join pause PASS')
    finally:
        c.close();c.thread.join(4)
        u.icon.set_visible(False)
        assert not c.thread.is_alive()
