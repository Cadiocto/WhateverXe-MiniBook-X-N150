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
                     ('partial','Частичный доступ'),('tls_error','Ошибка TLS'),('other_route','Другой маршрут'),
                     ('portal_possible','Возможен вход'),('unreachable','Без интернета')]:
        c.watch.status=key
        c.publish(0,'status',sim.s)
        spin()
        assert text in u.icon.get_tooltip_text(),u.icon.get_tooltip_text()
        assert v.info['source']=='umac'
        shot(v.panel,'217-'+key)
    def choose_open():
        controls=[w for w in v.dialog.get_message_area().get_children() if isinstance(w,Gtk.CheckButton)]
        assert len(controls)==1 and not controls[0].get_active()
        shot(v.dialog,'217-open-default')
        controls[0].set_active(True)
        v.dialog.response(Gtk.ResponseType.YES)
        return False
    GLib.timeout_add(200,choose_open)
    v.confirm(D)
    v.request.assert_called_with('join_open',D,True)
    v.request.reset_mock()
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
    # TL31 uses the production chooser. No GTK callback reads a profile.
    n1,n2,n3=[ap(i,'Мобильная точка') for i in (71,72,73)]
    sim.p.save(n1,'1'*64)
    sim.p.save(n2,'1'*64)
    c.aps=[dict(row(n3),psk=True)]
    c.stale=False
    c.scan_time=c.clock()
    c.publish(0,'scanned',sim.s)
    spin()
    v.request.reset_mock()
    with patch.object(v,'choose_profile',side_effect=AssertionError):
        v.choose(n3)
    v.request.assert_called_once_with('join',n3)
    sim.p.save(n2,'2'*64)
    c.settings.profile(n2,(False,6))
    c.publish(0,'scanned',sim.s)
    spin()
    v.full(1)
    spin()
    v.request.reset_mock()
    def pick():
        page=v.dialog.get_content_area().get_children()[0]
        assert not any(isinstance(w,Gtk.Entry) for w in page.get_children())
        selector=next(w for w in page.get_children() if isinstance(w,Gtk.ComboBoxText))
        go=v.dialog.get_widget_for_response(Gtk.ResponseType.OK)
        assert not go.get_sensitive() and selector.get_active()==-1
        selector.set_active(1)
        assert go.get_sensitive() and n2[1] in selector.get_active_text()
        shot(v.dialog,'217-tl31-profiles')
        v.dialog.response(Gtk.ResponseType.OK)
        return False
    GLib.timeout_add(100,pick)
    v.choose(n3)
    v.request.assert_called_once_with('join_profile',n3,n2)
    v.request.reset_mock()
    GLib.timeout_add(100,lambda:v.dialog.response(Gtk.ResponseType.CANCEL) or False)
    v.choose(n3)
    v.request.assert_not_called()
    v.known.list.select_row(v.known.rows[tuple(n1)])
    assert v.connect_saved.get_sensitive()
    v.connect_saved.clicked()
    v.request.assert_called_once_with('join_profile',n3,n1)
    v.request.reset_mock()
    def rekey_selected():
        page=v.dialog.get_content_area().get_children()[0]
        entry=next(w for w in page.get_children() if isinstance(w,Gtk.Entry))
        assert not entry.get_visibility() and entry.get_text()==''
        entry.set_text('new-fixture')
        v.dialog.response(Gtk.ResponseType.OK)
        return False
    GLib.timeout_add(100,rekey_selected)
    v.rekey.clicked()
    assert v.request.call_args.args==('join_profile',n3,n1,'new-fixture',True)
    print('GTK_TL31=PASS equivalent, explicit selection, cancellation, saved row and targeted rekey')
    v.hide(v.window)
    u.icon.set_visible(False)
    c.close()
    print('GTK217 real widgets + mocked iwx0, health states, portal launch and switch action PASS')
