#!/usr/bin/python3
"""AX101 Wi-Fi Tray 1.4.2 for MATE/GTK 3."""
import fcntl
import os
from pathlib import Path
import signal
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,GLib
from axio import V,usable
from controller import Controller
from storage import Profiles,private
from telemetry import Journal,safe_file

TEXT={
    'unavailable':'iwx0 недоступен, несовместим или занят. Выполните ax101-report. Наблюдение продолжается.',
    'cooldown':'Сеть пока недоступна. Следующая попытка через несколько минут.',
    'lease_retained':'Обновление не подтверждено. Прежняя аренда пока пригодна.',
    'joining':'Ожидание ассоциации и подтверждения ключа…',
    'addressing':'Ожидание подтверждённого адреса и маршрута…',
    'join_failed':'Не удалось подтвердить подключение. Проверьте ax101-report.',
    'auth_timeout':'Сеть не подтвердила подключение. Проверьте точку доступа и пароль.',
    'dhcp_timeout':'Ассоциация есть. Адрес или маршрут не подтверждён.',
    'mismatch':'Выбрана другая сеть. Попытка прекращена.',
    'backoff':'Подключение пока не подтверждено. Повтор через несколько секунд.',
    'preserved':'Текущее подключение сохранено.',
    'ready':'Подключено к Wi-Fi «%s». Получены адрес и маршрут.',
    'renew_requested':'Запрос на обновление отправлен. Подтверждение ожидается.',
    'renewed':'Аренда обновлена.',
    'renew_failed':'Обновление адреса не подтверждено.',
    'lost':'Подключение потеряно.',
    'unsaved':'Подключено к Wi-Fi «%s». Сохранить профиль не удалось.',
    'off':'Ручное отключение. Автоподключение приостановлено.',
    'leave_failed':'Автоподключение остановлено. Отключение не подтверждено.',
    'scan_failed':'Сканирование не удалось.',
    'conflict':'Адресом управляет другая конфигурация.',
    'failed':'Операция не выполнена. Проверьте ax101-report.',
    'internet':'Проверка HTTPS через iwx0 успешна.',
    'portal_possible':'Возможно, сеть требует входа через браузер.',
    'other_route':'Внешний маршрут проходит через другой интерфейс или недоступен.',
    'offline':'Нет подтверждённого адреса и маршрута.',
    'unknown':'Доступ в интернет не подтверждён.'}

def status(s):
    if s.get('wifi_seen') and not s.get('abi'):
        return 'iwx0 обнаружен. Состояние RUN216 не подтверждено, управление приостановлено'
    if not s.get('present'):
        return 'iwx0 недоступен'
    if s.get('managed'):
        return 'Сеть контролируется другой службой или её состояние неизвестно'
    if not s.get('net'):
        return 'Wi-Fi отключён'
    return s['net'][0]+(' · адрес и маршрут есть' if usable(s) else ' · адрес или маршрут не подтверждён')

class Tray:
    def __init__(self):
        home=Path.home()
        folder=private(home/'.local/share/ax101-216')
        self.fd=safe_file(folder/'tray.lock',os.O_RDWR|os.O_CREAT,0o600,os.getuid())
        fcntl.lockf(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.log=Journal(folder)
        self.log('start')
        self.state={}
        self.aps=[]
        self.saved={}
        self.message=''
        self.icon=Gtk.StatusIcon.new_from_icon_name('network-wireless')
        self.icon.set_title('Intel AX101 '+V)
        self.icon.set_visible(True)
        self.icon.set_tooltip_text('Intel AX101 · проверка сети…')
        self.icon.connect('activate',lambda i:self.menu(i,0,Gtk.get_current_event_time()))
        self.icon.connect('popup-menu',self.menu)
        self.ctrl=Controller(Profiles(home),self.enqueue,self.log)
        self.ctrl.thread.start()
        for sig in (signal.SIGTERM,signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,sig,self.quit)

    def quit(self,*_):
        self.ctrl.close()
        self.icon.set_visible(False)
        Gtk.main_quit()
        return False

    def enqueue(self,*args):
        GLib.idle_add(self.apply,*args)

    def apply(self,g,key,s,extra):
        if not self.ctrl.valid(g):
            return False
        self.state=s
        if key in ('ready','unsaved','off','preserved'):
            self.message=''
        if 'aps' in extra:
            self.aps=extra['aps']
        if 'profiles' in extra:
            self.saved=extra['profiles']
        if key=='checked':
            self.log('probe',op=g,**extra['checks'])
            key=extra['checks']['probe']
        if key=='scanned':
            self.message='Найдено сетей — %d'%len(self.aps)
        elif key in ('ready','unsaved'):
            self.message=TEXT[key]%s['net'][0]
            if extra.get('key_unsaved'):
                self.message+=' Новый ключ не сохранён.'
        elif key!='status':
            self.message=TEXT.get(key,'')
        elif (usable(s) or self.message in (TEXT['joining'],TEXT['addressing']) or
              (s.get('present') and self.message==TEXT['unavailable'])):
            self.message=''
        self.icon.set_from_icon_name('network-wireless' if usable(s) else 'network-offline')
        self.icon.set_tooltip_text(status(s)+'\n'+self.message)
        if key!='status':
            self.log('notify',op=g,phase=key)
        if key in ('ready','unsaved','auth_timeout','join_failed','dhcp_timeout','leave_failed',
                   'failed','mismatch','scan_failed','internet','unknown','other_route','offline',
                   'portal_possible','unavailable','lost','renew_failed','lease_retained','renewed','conflict'):
            try:
                gi.require_version('Notify','0.7')
                from gi.repository import Notify
                Notify.init('AX101')
                Notify.Notification.new('Intel AX101',GLib.markup_escape_text(self.message),'network-wireless').show()
            except Exception:
                self.log('gap',op=g)
        return False

    def menu(self,icon,button,when):
        menu=Gtk.Menu()
        self.popup=menu
        def add(text,callback=None,*args):
            item=Gtk.MenuItem.new_with_label(text)
            if callback:
                item.connect('activate',lambda *_:callback(*args))
            else:
                item.set_sensitive(False)
            menu.append(item)
        add('AX101 '+V+' · '+status(self.state))
        if self.message:
            add(self.message)
        add('Обновить список сетей',self.ctrl.submit,'scan')
        for a in self.aps:
            net=a['net']
            add('%s · %s · %s · %s'%(net[0],net[1][-5:],net[2],a['signal']),self.choose,net)
        for net in self.saved.values():
            add('Подключить сохранённую сеть '+net[0],self.ctrl.submit,'join',net)
            add('Изменить пароль для '+net[0],self.choose,net,True)
            add('Забыть '+net[0]+' · '+net[1][-5:],self.confirm,net,'forget')
        add('Обновить адрес DHCP',self.ctrl.submit,'renew')
        add('Проверить сеть и HTTPS (example.com)',self.ctrl.submit,'check')
        add('Отключить и остановить автоподключение',self.ctrl.submit,'leave')
        add('Выход',self.quit)
        menu.show_all()
        menu.popup(None,None,Gtk.StatusIcon.position_menu,icon,button,when)

    def confirm(self,net,kind):
        title=('Удалить сохранённые данные этой сети, включая RUN215?' if kind=='forget'
               else 'Подключиться к открытой сети без шифрования?')
        dlg=Gtk.MessageDialog(message_type=Gtk.MessageType.QUESTION,
                              buttons=Gtk.ButtonsType.YES_NO,text=title)
        dlg.format_secondary_text(net[0]+' · '+net[1])
        yes=dlg.run()==Gtk.ResponseType.YES
        dlg.destroy()
        if yes:
            self.ctrl.submit(kind,net)

    def choose(self,net,change=False):
        if net[2]=='none':
            return self.confirm(net,'join')
        if not change and self.saved.get(net[1])==net:
            return self.ctrl.submit('join',net)
        d=Gtk.Dialog(title='Подключение · '+net[0])
        d.add_buttons('Отмена',Gtk.ResponseType.CANCEL,'Подключиться',Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        e=Gtk.Entry()
        e.set_visibility(False)
        e.set_activates_default(True)
        e.set_placeholder_text('Пароль WPA2, 8–63 байта')
        remember=Gtk.CheckButton(label='Сохранить ключ этой сети для автоподключения')
        remember.set_active(change)
        d.get_content_area().pack_start(e,True,True,8)
        d.get_content_area().pack_start(remember,False,False,8)
        d.show_all()
        if d.run()==Gtk.ResponseType.OK:
            self.ctrl.submit('join',net,e.get_text(),remember.get_active())
        e.set_text('')
        d.destroy()

if __name__=='__main__':
    app=Tray()
    try:
        Gtk.main()
    finally:
        app.ctrl.close()
        app.ctrl.thread.join()
        app.log('stop')
