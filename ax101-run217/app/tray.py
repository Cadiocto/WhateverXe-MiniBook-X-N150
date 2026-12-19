#!/usr/bin/python3
"""AX101 Wi-Fi Tray 1.4.18 for MATE/GTK 3."""
import sys
if __name__=='__main__':
    sys.path.insert(0,'/usr/local/lib/ax101')
import time
import subprocess
import threading
import os
from pathlib import Path
import signal
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,GLib
from axio import V,usable
from manager import Manager,ready,level,PROBE_TEXT,measurement
from desktop import Instance
from storage import Profiles,private
from telemetry import Journal,safe_file

TEXT={
    'unavailable':'iwx0 недоступен, несовместим или занят. Выполните ax101-report. Наблюдение продолжается.',
    'cooldown':'Сеть пока недоступна. Следующая попытка через несколько минут.',
    'lease_retained':'Обновление не подтверждено. Прежняя аренда пока пригодна.',
    'joining':'Ожидание ассоциации и подтверждения ключа…',
    'addressing':'Ожидание подтверждённого адреса и маршрута…',
    'join_failed':'Не удалось подтвердить подключение. Проверьте ax101-report.',
    'auth_timeout':'Нет подтверждения от сети. Если пароль изменился, обновите его в сохранённых сетях.',
    'dhcp_timeout':'Ассоциация есть. Адрес или маршрут не подтверждён.',
    'source_restored':'Переход не удался. Прежняя сеть снова получила адрес и маршрут.',
    'source_failed':'Переход не подтверждён. Проверьте состояние прежней сети.',
    'mismatch':'Выбрана другая сеть. Попытка прекращена.',
    'backoff':'Подключение пока не подтверждено. Повтор через несколько секунд.',
    'preserved':'Текущее подключение сохранено.',
    'ready':'Подключено к Wi-Fi «%s». Получены адрес и маршрут.',
    'renew_requested':'Запрос на обновление отправлен. Подтверждение ожидается.',
    'renewed':'Адрес и маршрут по DHCP подтверждены.',
    'renew_failed':'Обновление адреса не подтверждено.',
    'lost':'Подключение потеряно.',
    'unsaved':'Подключено к Wi-Fi «%s». Сохранить профиль не удалось.',
    'searching':'Обновление списка…',
    'power_failed':'Выключение не подтверждено. Для включения нажмите «Отменить выключение».',
    'rescan':'Обновите список сетей перед подключением.',
    'off':'Ручное отключение. Автоподключение приостановлено.',
    'leave_failed':'Автоподключение остановлено. Отключение не подтверждено.',
    'scan_failed':'Сканирование не удалось.',
    'client_unknown':'Не подтверждён свой клиент DHCP. Сохраните отчёт в диагностике.',
    'client_busy':'DHCP занят или изменился. Дождитесь завершения и повторите выбор.',
    'conflict':'Адресом управляет другая конфигурация.',
    'failed':'Операция не выполнена. Проверьте ax101-report.',
    **PROBE_TEXT}

def status(s):
    if s.get('wifi_seen') and not s.get('abi'):
        return 'iwx0 обнаружен. Состояние iwx не подтверждено, управление приостановлено'
    if not s.get('present'):
        return 'iwx0 недоступен'
    if s.get('managed'):
        return 'Сеть контролируется другой службой или её состояние неизвестно'
    if not s.get('net'):
        return 'Нет подключения к Wi-Fi'
    return s['net'][0]+(' · адрес и маршрут есть' if usable(s) else ' · адрес или маршрут не подтверждён')

class Tray:

    def __init__(self,home,log,manager=Manager):
        from widgets import Views
        self.home=home
        self.log=log
        self.state={}
        self.aps=[]
        self.saved={}
        self.message=''
        self.reporting=False
        self.exiting=False
        self.icon=Gtk.StatusIcon.new_from_icon_name('network-wireless')
        self.icon.set_title('Intel AX101 '+V)
        self.icon.set_tooltip_text('Intel AX101 · проверка сети…')
        self.ctrl=manager(Profiles(home),self.enqueue,self.log)
        self.views=Views(self)
        self.icon.connect('activate',lambda i:self.views.popup())
        self.icon.connect('popup-menu',lambda *a:self.views.popup())
        self.icon.set_visible(True)

    def report(self,probe):
        if self.reporting:
            return
        self.reporting=True
        self.views.result.set_text('Подготовка отчёта…')
        self.views.sensitivity()
        def run():
            try:
                args=['/usr/bin/ax101-report']+(['--probe'] if probe else [])
                p=subprocess.run(args,cwd='/',stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                 timeout=80,check=True)
                path=Path(os.fsdecode(p.stdout).rstrip('\n'))
                if path.parent!=self.home or not path.name.startswith('AX101-REPORT-') or not path.is_file():
                    raise ValueError()
                result=str(path)
            except Exception:
                self.log('ui_error',phase='report')
                result='Не удалось создать отчёт.'
            GLib.idle_add(self.reported,result)
        threading.Thread(target=run,name='ax101-report',daemon=False).start()

    def reported(self,result):
        self.reporting=False
        if not self.exiting:
            self.views.result.set_text(result)
            self.views.sensitivity()
        return False

    def folder(self):
        from gi.repository import Gio
        def done(obj,r):
            try:
                Gio.AppInfo.launch_default_for_uri_finish(r)
            except Exception:
                self.views.result.set_text(str(self.home))
                self.log('ui_error',phase='folder')
        try:
            Gio.AppInfo.launch_default_for_uri_async(self.home.as_uri(),None,None,done)
        except Exception:
            self.views.result.set_text(str(self.home))
            self.log('ui_error',phase='folder')

    def quit(self,*_):
        if self.exiting:
            return False
        self.exiting=True
        self.ctrl.close()
        if self.views.dialog:
            self.views.dialog.response(Gtk.ResponseType.CANCEL)
        self.icon.set_visible(False)
        self.views.panel.hide()
        self.views.window.hide()
        GLib.idle_add(Gtk.main_quit)
        return False

    def enqueue(self,*args):
        GLib.idle_add(self.apply,*args)

    def apply(self,g,key,s,extra):
        if not self.ctrl.valid(g):
            return False
        # A GTK callback can be queued across several samples in one
        # operation. Reject obsolete success, notification and portal alike.
        stamp=extra.get('measurement')
        if stamp and stamp!=self.ctrl.watch.stamp():
            return False
        if stamp and stamp[-1] is not None:
            extra=dict(extra,probe_age=max(0,int(self.ctrl.clock()-stamp[-1])))
        if stamp:
            edits,_,_=self.ctrl.policy_view(extra.get('policy_rev',0))
            ext=edits.get('external')
            if not self.ctrl.prefs['external'] or ext and ext[2][1] is False:
                extra=dict(extra,prefs=dict(extra['prefs'],external=False))
        current=measurement(s,key,extra)
        if current!=extra.get('internet'):
            extra=dict(extra,internet=current)
            extra.pop('probe_age',None)
            if key=='checked':
                key='status'
        if self.message in PROBE_TEXT.values():
            self.message=''
        self.state=s
        if (extra.get('launch_portal') and extra.get('internet')=='portal'
                and ready(s) and s['net'][2]=='none' and not self.exiting):
            from gi.repository import Gio
            from reach import PORTAL_URL
            def launched(obj,res):
                try:
                    Gio.AppInfo.launch_default_for_uri_finish(res)
                except Exception:
                    self.log('ui_error',phase='portal')
            try:
                Gio.AppInfo.launch_default_for_uri_async(PORTAL_URL,None,None,launched)
            except Exception:
                self.log('ui_error',phase='portal')
        if key in ('ready','unsaved','off','preserved'):
            self.message=''
        if 'aps' in extra:
            self.aps=extra['aps']
        if 'profiles' in extra:
            self.saved=extra['profiles']
        if stamp and stamp[-1] is not None and stamp!=getattr(self,'displayed_stamp',None):
            self.displayed_stamp=stamp
            self.log('display',op=g,ticket=stamp[1],phase=current,
                     gui_ms=max(0,int(1000*(self.ctrl.clock()-stamp[-1]))))
        if key=='checked':
            # Watch owns the only measurement event. This records delivery.
            key=extra['checks']['probe']
        from widgets import issue_text
        if key in ('conflict','client_unknown','client_busy','unavailable') and issue_text(s,key):
            self.message=issue_text(s,key)
        elif key=='scanned':
            self.message=''
        elif key in ('ready','unsaved'):
            self.message=TEXT[key]%s['net'][0]
            if extra.get('key_unsaved'):
                self.message+=' Новый ключ не сохранён.'
        elif key!='status':
            self.message=TEXT.get(key,'')
        elif (usable(s) or self.message==TEXT['searching'] or self.message in (TEXT['joining'],TEXT['addressing']) or
              (s.get('present') and self.message==TEXT['unavailable'])):
            self.message=''
        self.icon.set_from_icon_name('network-wireless' if usable(s) else 'network-offline')
        self.icon.set_tooltip_text(status(s)+'\n'+self.message)
        if hasattr(self,'views'):
            self.views.update(key,s,extra,self.message)
        if key!='status':
            self.log('notify',op=g,phase=key)
        if not extra.get('prefs',{}).get('notify',True):
            return False
        if key in ('scan_failed','unavailable','failed'):
            now=time.monotonic()
            if now<getattr(self,'repeat_'+key,0):
                return False
            setattr(self,'repeat_'+key,now+60)
        if key in ('ready','unsaved','auth_timeout','join_failed','dhcp_timeout','leave_failed',
                   'failed','mismatch','source_restored','source_failed','scan_failed','internet','unknown','other_route','offline',
                   'portal','portal_possible','tls_error','partial','unavailable','lost','renew_failed','lease_retained','renewed','conflict','client_unknown','client_busy'):
            try:
                gi.require_version('Notify','0.7')
                from gi.repository import Notify
                Notify.init('AX101')
                Notify.Notification.new('Intel AX101',GLib.markup_escape_text(self.message),'network-wireless').show()
            except Exception:
                self.log('gap',op=g)
        return False

def main(argv,manager=Manager):
    if os.getuid()==0 or argv not in ([],['--show'],['--autostart']):
        return 2
    show=argv!=['--autostart']
    import pwd
    record=pwd.getpwuid(os.getuid())
    home=(Path(record.pw_dir) if record.pw_name=='admin' else Path.home()).resolve()
    if home.stat().st_uid!=os.getuid():
        return 2
    folder=private(home/'.local/share/ax101-216')
    log=Journal(home/'.local/share/ax101-217')
    lock=Instance(folder)
    def problem(t,e,trace):
        log('ui_error',phase='gtk',exc=t.__name__)
    sys.excepthook=problem
    try:
        try:
            first=lock.start(show)
        except (OSError,ValueError):
            log('ui_error',phase='ipc')
            return 1
        if not first:
            return 0
        log('launch',phase='desktop' if show else 'autostart')
        if not Gtk.init_check()[0]:
            log('ui_error',phase='gtk')
            return 1
        app=Tray(home,log,manager)
        def activate():
            if app.exiting:
                return False
            try:
                app.views.check_age()
                if lock.requested():
                    log('activate',phase='secondary')
                    if app.views.dialog:
                        app.views.dialog.present()
                    else:
                        app.views.full()
            except (OSError,ValueError):
                log('ui_error',phase='ipc')
                return False
            return True
        timer=GLib.timeout_add(180,activate)
        for sig in (signal.SIGTERM,signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,sig,app.quit)
        if show:
            app.views.full()
        start=time.monotonic()
        app.ctrl.thread.start()
        log('start',ms=int((time.monotonic()-start)*1000))
        try:
            Gtk.main()
        finally:
            app.ctrl.close()
            app.ctrl.thread.join()
            log('stop',phase='exit')
        return 0
    finally:
        lock.release()

if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
