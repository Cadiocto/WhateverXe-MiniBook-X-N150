import time,resource,gc,warnings,sys,os
from fixtures import *
from unittest.mock import Mock,patch
import tray
from widgets import Gtk,GLib,Gdk,position,tooltip,describe,Networks,level

out=Path(sys.argv[1]).absolute()
out.mkdir(parents=True,exist_ok=True)
def spin(seconds=.09):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(.002)

def shot(win,name):
    spin(.22)
    w=win.get_window()
    width,height=win.get_size()
    pix=Gdk.pixbuf_get_from_window(w,0,0,width,height)
    assert pix
    pix.savev(str(out/(name+'.png')),'png',[],[])
    print(name,width,height,flush=True)

def report_error(*args):
    sys.__excepthook__(*args)
    os._exit(55)
sys.excepthook=report_error
with tempfile.TemporaryDirectory() as td:
    home=Path(td)
    auto=home/desktop.AUTO
    auto.parent.mkdir(parents=True)
    auto.write_text(desktop.entry(True))
    sim=Sim(home)
    j=telemetry.Journal(home/'jour',boot=('a'*12,1))
    u=tray.Tray(home,j)
    v=u.views
    c=u.ctrl
    c.call=sim.call
    c.smf_due=1e11
    c.smf='online'
    c.pause=sim.tick
    c.clock=lambda:sim.t
    c.prefs['notify']=False
    v.request=Mock()
    sim.s=state(A,True)
    c.work(0,'scan',())
    spin()
    assert u.icon.get_tooltip_text()==tooltip(sim.s,'scanned',v.info)
    print('Gtk',Gtk.get_major_version(),Gtk.get_minor_version(),Gtk.get_micro_version(),
          'theme',os.environ.get('GTK_THEME'),'dpi scale',os.environ.get('GDK_DPI_SCALE',1))
    print('tooltip',repr(u.icon.get_tooltip_text()))
    assert '2,4 ГГц' in u.icon.get_tooltip_text() and A[0] in u.icon.get_tooltip_text()
    assert 'неизвестен' in tooltip(state(A,True,freq=0,signal='?'),'status',v.info)
    assert 'Частота' not in tooltip(state(A,True,freq=0),'status',v.info)
    assert 'неизвестно' in describe(state(abi=False,wifi_seen=True),'status',v.info)
    v.popup()
    spin()
    assert v.panel.get_visible()
    v.panel.emit('focus-out-event',Gdk.Event.new(Gdk.EventType.FOCUS_CHANGE))
    spin()
    assert not v.panel.get_visible() and not c.closed
    v.popup((1300,0,24,24))
    spin()
    assert v.panel.get_visible()
    shot(v.panel,'01-panel')
    v.panel.resize(390,454)
    spin(.23)
    assert v.panel.get_size()[1]<=454
    a=v.viewport.get_vadjustment()
    assert a.get_upper()>a.get_page_size()
    a.set_value(a.get_upper()-a.get_page_size())
    spin()
    assert a.get_value()>0
    a.set_value(0)
    v.panel.resize(390,692)
    spin(.15)
    print('compact viewport 454 px overflow reachable PASS')
    c.publish(0,'joining',state())
    shot(v.panel,'02-connecting')
    c.publish(0,'addressing',state(A))
    shot(v.panel,'03-address')
    v.request.reset_mock()
    v.pages[0].switch.set_active(False)
    v.request.assert_called_once_with('power_off')
    c.work(0,'power_off',())
    shot(v.panel,'04-off')
    assert all(not w.get_sensitive() for w in (v.pages[0].join,v.pages[0].leave,v.pages[0].refresh))
    assert not v.pages[0].switch.get_active()
    v.request.reset_mock()
    v.pages[0].switch.set_active(True)
    v.request.assert_called_once_with('power_on')
    c.work(0,'power_on',())
    spin()
    sim.s=state(A,True)
    c.work(0,'scan',())
    spin()
    v.full()
    shot(v.window,'05-manager')
    for num,name in enumerate(('06-profiles','07-settings','08-diagnostics'),1):
        v.full(num)
        if num==1:
            v.known.list.select_row(v.known.rows[tuple(B)])
        shot(v.window,name)
    v.full()
    v.request.reset_mock()
    v.settings['refresh'].set_active(False)
    v.request.assert_called_once_with('preference','refresh',False)
    v.request.reset_mock()
    v.priority.set_value(4)
    v.request.assert_called_once_with('profile',B,True,4)
    v.request.reset_mock()
    def cancel():
        shot(v.dialog,'09-password')
        group=v.dialog.get_content_area().get_children()[0]
        entry=[w for w in group.get_children() if isinstance(w,Gtk.Entry)][0]
        assert not entry.get_visibility()
        b=v.dialog.get_widget_for_response(Gtk.ResponseType.OK)
        assert not b.get_sensitive()
        entry.set_text('A'*8)
        assert b.get_sensitive()
        entry.set_text('Я'*32)
        assert not b.get_sensitive()
        v.dialog.response(Gtk.ResponseType.CANCEL)
        return False
    GLib.timeout_add(200,cancel)
    v.choose(E)
    v.request.assert_not_called()
    v.request.reset_mock()
    GLib.timeout_add(70,lambda:v.dialog.response(Gtk.ResponseType.YES) or False)
    v.confirm(B,True)
    v.request.assert_called_once_with('forget',B)
    sim.aps+=[row(ap(i,'Тест '+str(i)+' '+('x'*18)),'good',2) for i in range(10,65)]
    sim.aps.append(row(ap(70,B[0]),'good'))
    c.work(0,'scan',())
    spin()
    w=v.pages[1].networks
    r=w.rows[tuple(B)]
    w.list.select_row(r)
    assert w.scroll.get_vadjustment().get_upper()>w.scroll.get_vadjustment().get_page_size()
    sim.aps.reverse()
    c.work(0,'scan',())
    spin()
    assert w.rows[tuple(B)]==r and w.chosen==B and len(w.rows)>50
    shot(v.window,'10-long-list')
    sim.aps=[a for a in sim.aps if a['net']!=B]
    c.work(0,'scan',())
    spin()
    assert w.chosen!=B and tuple(B) not in w.rows
    g=c.seq
    c.submit('leave')
    assert u.apply(g,'ready',state(B,True),{}) is False and u.state['net']!=B
    assert u.ctrl is c
    v.window.close()
    spin()
    assert not v.window.get_visible() and not c.closed
    v.popup((1300,998,24,24))
    spin()
    event=Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    event.keyval=Gdk.KEY_Escape
    v.panel.emit('key-press-event',event)
    assert not v.panel.get_visible()
    for y in (0,730):
        x1,y1=position((0,0,1024,760),(1000,y,24,24),390,692)
        assert 0<=x1<=634 and 0<=y1<=68
    print('UI 01-07 geometry, Escape, settings, saved, password, stale, 61 AP PASS')
    sim.aps=APS
    c.pending=None
    c.work(c.seq,'scan',())
    spin()
    v.request.reset_mock()
    def resources():
        gc.collect()
        return [len(os.listdir('/proc/self/fd')),len(os.listdir('/proc/self/task')),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss]
    before=resources()
    for idx in range(300):
        v.full(idx%4)
        v.hide(v.window)
        c.work(c.seq,'scan' if idx%2 else 'poll',())
        if idx%10==0:
            spin(.01)
    spin(.4)
    after=resources()
    print('GTK 300 show/hide, 150 scan, 150 poll, FD/threads/peak KiB',before,after)
    assert after[0]<=before[0]+5 and after[1]<=before[1]+6 and after[2]-before[2]<65536
    u.icon.set_visible(False)
    c.close()
