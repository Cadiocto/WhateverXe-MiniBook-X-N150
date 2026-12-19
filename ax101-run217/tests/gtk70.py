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

def exercise(dark,index):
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
        page=v.pages[index]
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
        for panel in v.pages:
            assert panel.resume.get_sensitive() and panel.resume.get_visible()
            assert not panel.switch.get_active()
            assert 'Поиск приостановлен' in panel.source.get_text() and '6 с' in panel.source.get_text()
            assert panel.card[0][1].get_text()=='Выключение не подтверждено'
        assert v.info.get('aps') and v.info['stale']
        if index:page.resume.clicked()
        else:page.switch.emit('state-set',True)
        flush()
        ready(b,A)
        assert v.on() and v.can() and v.state['net']==A and b.steps==['wpa','ACK']
        assert off==[1] and not m.prefs['switch']
        phases=[z.get('phase') for k,z in b.logs if k=='command' and z.get('action')=='radio_off']
        assert phases==['issued'],phases
        from widgets import tooltip,issue_text
        for changes,word in ((dict(config='static'),'статический'),
                (dict(config='conflict',duplicate_flag=True),'Дубликат'),
                (dict(config='disabled'),'отключён'),(dict(config='unknown'),'прочитать')):
            sample=dict(v.state,**changes)
            assert word in issue_text(sample,'conflict') and word in tooltip(sample,'conflict',v.info)
        assert 'Клиент DHCP' in tooltip(dict(v.state,unconfirmed=True),'client_unknown',v.info)
        t.icon.set_visible(False)
        v.panel.hide()
        v.window.hide()
        print('GTK70',dark,index,'cold scan, failed OFF, single notify, ON to BOUND PASS',flush=True)
for dark in (True,False):
    for index in (0,1):exercise(dark,index)
print('GTK70=PASS 4')
