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
    if os.getenv('GTK_THEME') in ('Adwaita','Adwaita:dark'):
        offset=5*pix.get_rowstride()+5*pix.get_n_channels()
        rgb=list(pix.get_pixels()[offset:offset+3])
        assert (sum(rgb)<3*128)==os.getenv('GTK_THEME').endswith(':dark'),rgb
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
    import survey,reach
    sim.s=state(A,True,survey=survey.meta(lambda n:'1-6-2-2-0-0-300-1'))
    c.watch=reach.Watch(c.clock)
    c.watch.reset(reach.identity(sim.s))
    c.watch.due=9999
    c.watch.last=0
    def dispatch(action,**kw):
        r=sim.call(action,**kw)
        if action=='scan':r.update(source='umac',age_ms=1500,seq=6)
        return r
    c.call=dispatch
    c.watch.status='internet'
    c.work(0,'scan',())
    spin()
    v.popup((420,0,24,24))
    spin()
    for key,text in [('internet','Интернет доступен'),('dns_down','DNS недоступен'),
                     ('portal_possible','Возможен вход'),('unreachable','Без интернета')]:
        c.watch.status=key
        c.publish(0,'status',sim.s)
        spin()
        assert text in u.icon.get_tooltip_text(),u.icon.get_tooltip_text()
        assert v.info['source']=='umac'
        shot(v.panel,'217-'+key)
    c.publish(0,'status',dict(sim.s,checking_radio=1))
    spin()
    assert 'Проверка радиосвязи' in u.icon.get_tooltip_text()
    assert not v.state.get('signal')
    assert 'Интернет доступен' not in u.icon.get_tooltip_text()
    shot(v.panel,'217-watchdog')
    from gi.repository import Gio
    opened=state(D,True,survey=sim.s['survey'],port_valid=True,epoch=22,started_ns=90,
                 ack_match=True,onlink=True)
    c.watch.reset(reach.identity(opened))
    c.watch.status='portal'
    c.watch.due=9999
    c.portal_run=(tuple(D),22,90)
    with patch.object(Gio.AppInfo,'launch_default_for_uri_async') as browser:
        for i in range(3):
            c.publish(0,'status',opened)
            spin()
        assert browser.call_count==1 and browser.call_args.args[0]==reach.PORTAL_URL
        assert 'Требуется авторизация' in u.icon.get_tooltip_text()
        shot(v.panel,'217-portal')
    c.watch.reset(reach.identity(sim.s))
    c.watch.due=9999
    c.watch.status='internet'
    c.publish(0,'status',sim.s)
    spin()
    v.hide(v.panel)
    v.full(2)
    spin()
    v.settings['switch'].set_active(True)
    assert v.request.called
    shot(v.window,'217-settings')
    v.hide(v.window)
    u.icon.set_visible(False)
    c.close()
    print('GTK217 real widgets + mocked iwx0, health states, portal launch and switch action PASS')
