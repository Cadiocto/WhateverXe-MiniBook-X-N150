"""GTK3 views. No privileged operations or network commands on this thread."""
from functools import lru_cache
import gi
import time
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,GLib,GdkPixbuf,Pango
from axio import radio_allowed,ip_issue
from manager import ready,safe,level,PROBE_TEXT,measurement
from reach import (HOSTS,WEB,BACKUP,MAX_AGE,ONLINE_INTERVAL,PORTAL_INTERVAL,RETRY_INTERVAL,
                   SWITCH_FAILURES,SWITCH_WINDOW,SWITCH_COOLDOWN)

PROBE_HINT=('Системный DNS и проверка через iwx0. Адреса — '+', '.join((*HOSTS,WEB,BACKUP))+
            '. Повтор после успеха через %d с, после обнаружения портала через %d с, '
            'при других результатах через %d с.'%(ONLINE_INTERVAL,PORTAL_INTERVAL,RETRY_INTERVAL))
AUTO_HINT=('Сохранённые сети WPA и только явно разрешённые открытые сети. '
           'Для каждой открытой точки разрешение по умолчанию выключено.')
SWITCH_HINT=('При недоступности интернета или отказе DNS нужны минимум %d проверок '
             'с ошибкой за период от %d с. Между переходами не менее %d мин. '%(
              SWITCH_FAILURES,SWITCH_WINDOW,SWITCH_COOLDOWN//60)+AUTO_HINT)
from axio import V

CSS=b"""
.ax {background:#eeeeee;color:#222629;font-size:14px;}
.ax label {color:#212629;}
.ax .heading {font-weight:bold;font-size:18px;}
.ax .strong {font-weight:bold;font-size:15px;}
.ax .muted {color:#656b70;}
.ax .small {font-size:12px;}
.ax .positive {color:#28773c;}
.ax .problem {color:#934c25;}
.ax .card {background:#fafafa;border:1px solid #d6d7d8;border-radius:6px;padding:10px 12px;}
.ax .air {background:white;border:1px solid #d8dadd;border-radius:6px;}
.ax list {background:white;}
.ax row {padding:8px 10px;border-bottom:1px solid #ebeced;}
.ax row:hover {background:#f1f5f7;}
.ax row:selected {background:#dce9f5;}
.ax button {padding:5px 9px;min-height:21px;color:#232629;background:#f8f8f7;border:1px solid #c9c7c4;text-shadow:none;}
.ax button:hover {background:#fff;border-color:#99a8af;}
.ax button:active {background:#dde7ee;}
.ax button:disabled {background:#f2f2f2;color:#868d90;}
.ax entry {color:#212629;background:#fff;}
.ax image {color:#424a50;}
.ax button:disabled image {color:#9fa3a5;}
.ax .air row:selected image {color:#323d42;}
.ax .flat {color:#212629;}
.ax spinbutton, .ax spinbutton button {background:#fff;color:#212629;}
.ax spinbutton button {padding:2px 6px;}
.ax .flat label {text-shadow:none;}
.ax button.flat {background:transparent;box-shadow:none;border-color:transparent;padding:4px;}
.ax button.flat:hover {background:#dce6ee;}
.ax button.pill {border-radius:18px;}
.ax button:disabled label {color:#96999b;}
.ax switch {background:#929292;border:0;border-radius:20px;min-width:50px;min-height:26px;}
.ax switch:checked {background:#4b8550;}
.ax switch slider {background:white;border-radius:16px;min-width:20px;min-height:20px;margin:3px;}
.ax switch image {opacity:0;}
.ax notebook > header {background:#eeeeee;}
.ax notebook > stack {background:#eeeeee;}
.ax notebook tab {padding:6px 8px;min-height:25px;}
.ax notebook tab:checked {box-shadow:inset 0 -3px #498650;}
.ax .bar {background:#d6d8d9;}
.ax.popup {border:1px solid #b2b6b8;}
.ax.dialog {padding:14px;}
.ax button:focus, .ax row:focus {outline-color:#4984b0;}
"""
H=Gtk.Orientation.HORIZONTAL
VTC=Gtk.Orientation.VERTICAL
# Use the desktop's actual background, including a dark variant under
# the same GTK theme name. Keep the approved light palette unchanged.
DARK=b"""
.ax, .ax notebook > header, .ax notebook > stack {background:#262a2e;color:#eef1f3;}
.ax label, .ax .flat {color:#eef1f3;}
.ax .muted {color:#c1c8cc;}
.ax .positive {color:#94df9c;}
.ax .problem {color:#ffb982;}
.ax .card {background:#30353a;border-color:#485158;}
.ax .air, .ax list {background:#24292e;border-color:#485158;}
.ax row {border-color:#3e474f;}
.ax row:hover {background:#343e46;}
.ax row:selected, .ax button.flat:hover {background:#2c4a60;}
.ax button {background:#3a424a;color:#eef1f3;border-color:#5e6971;}
.ax button:hover {background:#48535e;}
.ax button:active {background:#304d64;}
.ax button:disabled {background:#30353a;color:#929ca1;}
.ax button:disabled label, .ax button:disabled image {color:#929ca1;}
.ax entry, .ax spinbutton, .ax spinbutton button {color:#eef1f3;background:#1f2428;}
.ax image, .ax .air row:selected image {color:#dde7ee;}
.ax .bar, .ax switch {background:#535e67;}
.ax switch:checked {background:#447b4c;}
.ax.popup {border-color:#525e67;}
"""

def theme():
    sheet=Gtk.CssProvider()
    def apply(*args):
        found,bg=Gtk.Box().get_style_context().lookup_color('theme_bg_color')
        dark=found and (bg.red*.2126+bg.green*.7152+bg.blue*.0722)<.5
        sheet.load_from_data(CSS+DARK if dark else CSS)
        return False
    apply()
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),sheet,610)
    settings=Gtk.Settings.get_default()
    for prop in ('gtk-theme-name','gtk-application-prefer-dark-theme'):
        settings.connect('notify::'+prop,lambda *_:GLib.idle_add(apply))

def style(w,*names):
    for name in names:
        w.get_style_context().add_class(name)
    return w

def toggle(w,name,active):
    c=w.get_style_context()
    (c.add_class if active else c.remove_class)(name)

def box(vertical=False,space=8):
    return Gtk.Box(orientation=VTC if vertical else H,spacing=space)

def put(parent,child,expand=False):
    parent.pack_start(child,expand,True,0)
    return child

def label(text='',*names,end=False,clip=False):
    w=style(Gtk.Label(label=text,xalign=1 if end else 0),*names)
    if clip:
        w.set_ellipsize(Pango.EllipsizeMode.END)
        w.set_max_width_chars(25)
    return w

def icon(n):
    theme=Gtk.IconTheme.get_default()
    fallback={'utilities-system-monitor-symbolic':'system-search-symbolic',
              'changes-prevent-symbolic':'object-locked-symbolic',
              'user-bookmarks-symbolic':'folder-symbolic'}
    if not theme.has_icon(n):
        n=fallback.get(n,n.split('-symbolic')[0])
    return Gtk.Image.new_from_icon_name(n,Gtk.IconSize.MENU)

def button(text,cb,symbol=None,link=False):
    b=Gtk.Button()
    if link:
        style(b,'flat')
        h=box(False,11)
        b.add(h)
        if symbol:
            put(h,icon(symbol))
        put(h,label(text),True)
        if text!='Выход':
            put(h,icon('go-next-symbolic'))
    else:
        b.set_label(text)
    b.get_accessible().set_name(text)
    b.connect('clicked',lambda *_:cb())
    return b

def visible(w,on):
    w.set_no_show_all(not on)
    if on:
        w.show_all()
    else:
        w.hide()

@lru_cache(maxsize=60)
def graphic(on=True,linked=False,n=0,size=22,bars=False):
    col='#347f40' if linked else '#636a70'
    if bars:
        d=''.join('<rect x="%s" y="%s" width="4" height="%s" rx="0.7" fill="%s"/>'%
                 (2+5*i,17-h,h,'#4b884d' if n>i else '#d3d6d8') for i,h in enumerate([4,7,10,13,16]))
        vb='0 0 28 18'
    else:
        vb='0 0 24 24'
        d='<circle cx="12" cy="19" r="1.6" fill="'+col+'"/>'
        for i,path in enumerate(('M8 15 Q12 11 16 15','M5 11 Q12 5 19 11','M2 7 Q12 -1 22 7')):
            stroke=col if not linked or n>=(1,3,4)[i] else '#a7b0aa'
            d+='<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-linecap="round"/>'%(path,stroke)
        if not on:
            d+='<path d="M3 2 L22 21" stroke="#eeeeee" stroke-width="5"/><path d="M3 3 L21 21" stroke="#666" stroke-width="2"/>'
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%s">%s</svg>'%(size,int(size*.65) if bars else size,vb,d)
    loader=GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.write(svg.encode())
    loader.close()
    return loader.get_pixbuf()

def band(freq):
    if 2412<=freq<=2484:
        return '2,4 ГГц'
    if 4900<=freq<=5900:
        return '5 ГГц'
    return '—'

def signal(s):
    return ['неизвестен','очень слабый','слабый','хороший','очень хороший','отличный'][level(s.get('signal'))]

def issue_text(s,key):
    issue=ip_issue(s)
    if issue:
        return {'duplicate':'Дубликат адреса IPv4','static':'Задан статический адрес IPv4',
                'object_disabled':'Объект DHCP отключён. Проверьте конфигурацию iwx0/v4',
                'address_conflict':'Конфликт настроек IP',
                'observation_failed':'Не удалось прочитать состояние сети'}[issue]
    if key=='client_busy':
        return 'Клиент DHCP занят. Дождитесь следующей проверки'
    if key=='client_unknown' or key=='conflict' and s.get('unconfirmed'):
        if not s.get('net'):
            return 'Подключение не начато. Клиент DHCP не подтверждён. Ждём согласованных данных'
        return 'Клиент DHCP не подтверждён. Ждём данные текущего подключения'
    return ''

def describe(s,key,info):
    if not info.get('prefs',{}).get('enabled',True):
        return 'Wi-Fi выключен' if info.get('confirmed') else 'Выключение не подтверждено'
    if s.get('fw_hold'):
        return 'Пауза после сбоев Wi-Fi'
    if s.get('fw_dead'):
        return 'Восстановление Wi-Fi…'
    if not s.get('managed') and issue_text(s,key):
        return issue_text(s,key)
    if key=='joining':
        return 'Подключение…'
    if key in ('addressing','dhcp_timeout') and s.get('net'):
        if s.get('tentative'):
            return 'Ожидание проверки уникальности IP'
        if s.get('lease')=='BOUND' and s.get('unconfirmed'):
            return ('Нет подтверждения новой аренды' if not s.get('dhcp_recv')
                    else 'Проверка адреса и маршрута')
        return 'DHCP не ответил вовремя' if key=='dhcp_timeout' else 'Получение IP…'
    if s.get('wifi_seen') and not s.get('abi'):
        return 'Состояние неизвестно'
    if not s.get('present'):
        return 'Драйвер недоступен' if s else 'Проверка состояния…'
    if not safe(s):
        if s.get('managed'):
            return 'Управление не проверено' if s.get('rcs',{}).get('nwam') else 'Другая служба'
        return 'Состояние неизвестно'
    if (s.get('survey') or {}).get('disabled'):
        return 'Включение не подтверждено'
    if s.get('checking_radio') and s.get('net'):
        return 'Проверка радиосвязи…'
    if (s.get('radio_lost') or key=='lost') and not s.get('net'):
        return 'Связь потеряна · поиск сетей' if info.get('prefs',{}).get('auto') else 'Точка недоступна'
    if key=='searching':
        return 'Обновление списка…' if ready(s) else 'Поиск сетей…'
    if ready(s):
        return {'internet':'Интернет доступен','checking':'Проверка интернета…',
                'temporary':'Временный сбой','unreachable':'Без интернета',
                'dns_down':'DNS недоступен','gateway_down':'Шлюз недоступен',
                'partial':'Частичный доступ','tls_error':'Ошибка TLS','other_route':'Другой маршрут',
                'portal':'Требуется авторизация','portal_possible':'Возможен вход в сеть',
                'unknown':'Интернет не проверен'}.get(measurement(s,key,info),'Подключено')
    return ('Нет адреса или маршрута' if key=='dhcp_timeout' else 'Получение IP…') if s.get('net') else 'Не подключено'

def pause_text(info):
    if not info.get('prefs',{}).get('enabled',True):
        return ''
    if info.get('manual'):
        return ('Ручная пауза · автоподключение включено' if info.get('prefs',{}).get('auto',True)
                else 'Ручная пауза · автоподключение выключено')
    if not info.get('prefs',{}).get('auto',True):
        return 'Автоподключение выключено в настройках'
    if info.get('join_pause')=='retry':
        return 'Пауза после ошибки. Повтор автоматически'
    if info.get('join_pause')=='failed':
        return 'Автоподключение на паузе после ошибки'
    return ''

def tooltip(s,key,info):
    text=describe(s,key,info)
    if ready(s) and info.get('prefs',{}).get('enabled',True):
        text+=(' к ' if text=='Подключено' else '\n')+s['net'][0]+'\nСигнал: '+signal(s)
        if band(s.get('freq',0))!='—':
            text+='\nЧастота: '+band(s['freq'])
    if measurement(s,key,info)=='internet' and 'probe_age' in info:
        text+='\nПроверено %d с назад'%info['probe_age']
    if info.get('confirmed'):
        text+=' программно'
    pause=pause_text(info)
    return text+('\n'+pause if pause else '')

def position(area,anchor,width,height):
    x,y,w,h=area
    a,b,c,d=anchor
    top=b-height-4
    bottom=b+d+4
    py=bottom if bottom+height<=y+h or top<y else top
    return (max(x,min(a+c-width,x+w-width)),max(y,min(py,y+h-height)))

class NetworkRow(Gtk.ListBoxRow):
    def __init__(self,net):
        super().__init__()
        self.net=net
        self.order=0
        row=box(False,8)
        self.add(row)
        self.wifi=put(row,Gtk.Image())
        names=put(row,box(True,1),True)
        self.name=put(names,label(net[0],clip=True))
        self.note=put(names,label('','small','muted',clip=True))
        self.lock=put(row,icon('changes-prevent-symbolic'))
        self.bars=put(row,Gtk.Image())
        self.band=put(row,label('','small','muted',end=True))
        self.band.set_width_chars(7)
        self.set_tooltip_text(net[0]+' · '+net[1]+' · '+net[2].upper())
    def update(self,a,active,saved,duplicate,available=True):
        n=level(a.get('signal'))
        self.wifi.set_from_pixbuf(graphic(True,active,n,18))
        self.bars.set_from_pixbuf(graphic(n=n,size=25,bars=True))
        self.bars.set_tooltip_text(signal(a))
        self.band.set_tooltip_text(('%s МГц · канал %s'%(a['freq'],a['channel']))
            if a.get('freq') and a.get('channel') else None)
        self.band.set_text(a.get('frequency') or {2:'2,4 ГГц',5:'5 ГГц'}.get(a.get('band'),'—'))
        sec=self.net[2]
        visible(self.lock,sec in ('wpa','wep'))
        text='Подключено' if active else 'Вне зоны' if not available else 'Сохранено' if saved else ''
        if sec=='none':
            text='Открытая сеть' if not active else 'Подключено · Открытая'
        if sec not in ('wpa','none'):
            text='Несовместимая защита'
        if duplicate:
            text=(text+' · ' if text else '')+self.net[1]
        self.note.set_text(text)
        toggle(self.note,'positive',active)
        visible(self.note,bool(text))

class Networks:
    def __init__(self,ui,saved=False):
        self.ui,self.saved=ui,saved
        self.rows={}
        self.chosen=None
        self.changing=False
        self.scroll=style(Gtk.ScrolledWindow(),'air')
        self.scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        self.scroll.set_min_content_height(80)
        self.list=Gtk.ListBox()
        self.list.set_sort_func(lambda x,y:x.order-y.order)
        self.list.connect('row-selected',self.select)
        self.list.connect('row-activated',lambda l,r:self.activate(r.net))
        self.list.set_activate_on_single_click(False)
        self.scroll.add(self.list)
        self.empty=label('','muted')
        self.empty.set_justify(Gtk.Justification.CENTER)
        self.empty.set_xalign(.5)
        self.list.set_placeholder(self.empty)
    def select(self,w,row):
        if not self.changing:
            self.chosen=row.net if row else None
            self.ui.sensitivity()
    def activate(self,n,change=False):
        if not n or (not change and not self.allowed(n)):
            return
        actual=self.available(n)
        self.ui.choose(actual,change,n if actual!=n else None)

    def available(self,n):
        if not self.saved or not n:
            return n
        info=self.ui.info
        candidates=[a for a in info.get('aps',[]) if
                    (info.get('owners',{}).get(tuple(a['net']))==n or
                     n in info.get('choices',{}).get(tuple(a['net']),()))]
        if candidates:
            return max(candidates,key=lambda a:(a['net']==n,level(a.get('signal'))))['net']
        return n
    def allowed(self,n):
        n=self.available(n)
        u=self.ui
        if not n or n[2] not in ('wpa','none') or not u.can() or u.info.get('stale',True):
            return False
        if n[2]=='none' and u.saved.get(n[1],n)!=n:
            return False
        return n!=u.state.get('net') and any(n==a['net'] for a in u.info.get('aps',[]))
    def update(self):
        u=self.ui
        s=u.state
        current=s.get('net') if ready(s) and u.on() else None
        aps={tuple(a['net']):a for a in u.info.get('aps',[]) if u.on() or not u.info.get('confirmed')}
        if current:
            aps[tuple(current)]=dict(net=current,signal=s.get('signal'),frequency=band(s.get('freq',0)))
        arr=[dict(aps.get(tuple(self.available(n)),{}),net=n) for n in u.saved.values()] if self.saved else list(aps.values())
        arr.sort(key=lambda a:(a['net']!=current,-level(a.get('signal')),a['net'][0].casefold(),a['net'][1]))
        keys={tuple(a['net']) for a in arr}
        self.changing=True
        for key in set(self.rows)-keys:
            self.list.remove(self.rows.pop(key))
        if self.chosen and tuple(self.chosen) not in keys:
            self.chosen=None
        if not self.chosen and current and tuple(current) in keys:
            self.chosen=current
        from collections import Counter
        counts=Counter(a['net'][0] for a in arr)
        for i,a in enumerate(arr):
            n=a['net']
            k=tuple(n)
            if k not in self.rows:
                row=self.rows[k]=NetworkRow(n)
                row.show_all()
                self.list.add(row)
            r=self.rows[k]
            r.order=i
            actual=self.available(n)
            r.update(a,current==actual,u.saved.get(n[1])==n or k in u.info.get('owners',{}),counts[n[0]]>1,
                     tuple(actual) in aps and (current==actual or not u.info.get('stale')))
        self.list.invalidate_sort()
        if self.chosen:
            self.list.select_row(self.rows[tuple(self.chosen)])
        self.empty.set_text('Нет сохранённых сетей' if self.saved else
                            'Поиск сетей…' if u.key=='searching' else 'Доступные сети не найдены')
        self.empty.show()
        self.changing=False

class Page:
    def __init__(self,ui,compact):
        self.ui=ui
        root=self.root=box(True,9)
        row=put(root,box())
        put(row,label('Wi-Fi','strong'),True)
        self.switch=put(row,Gtk.Switch())
        self.switch.get_accessible().set_name('Wi-Fi')
        self.switch.connect('state-set',ui.switch)
        self.flag=put(row,label('ВКЛ','strong'))
        card=style(put(root,box(True,5)),'card')
        self.card=[]
        for t in ('Статус','Сеть','Сигнал','IP-адрес'):
            r=put(card,box())
            put(r,label(t,'muted'),True)
            w=put(r,Gtk.Image() if t=='Сигнал' else label('',end=True,clip=True))
            self.card.append((r,w))
        style(self.card[1][1],'strong')
        row=put(root,box())
        put(row,label('Доступные сети','strong'),True)
        self.source=put(row,label('','muted','small'))
        self.networks=Networks(ui)
        put(root,self.networks.scroll,True)
        self.off=style(put(root,box(True,6),True),'card')
        self.off.set_valign(Gtk.Align.CENTER)
        put(self.off,Gtk.Image.new_from_pixbuf(graphic(False,False,0,38)))
        for t in ['Wi-Fi выключен программно','Включите Wi-Fi для поиска сетей']:
            w=put(self.off,label(t,'muted'))
            w.set_xalign(.5)
        self.actions=put(root,box())
        self.actions.set_homogeneous(True)
        self.join=style(put(self.actions,button('Подключиться',lambda:ui.choose(self.networks.chosen)),True),'pill')
        self.leave=style(put(self.actions,button('Отключиться',lambda:ui.request('leave')),True),'pill')
        self.resume=put(root,button('Возобновить автоподключение',lambda:ui.request('resume' if ui.on() else 'power_on')))
        self.note=put(root,label('','small','problem',clip=True))
        self.refresh=button('Обновить список сетей',lambda:ui.request('scan'),'view-refresh-symbolic',True)
        if not compact:
            put(root,self.refresh)
    def render(self):
        u=self.ui
        on=u.on()
        s=u.state
        confirmed=u.info.get('confirmed')
        active=ready(s) and on
        self.switch.set_active(on)
        self.switch.set_state(on)
        self.switch.set_sensitive(not u.power_wait)
        self.flag.set_text(('ВКЛ' if on and radio_allowed(s) and not (s.get('survey') or {}).get('disabled') else 'ВЫКЛ' if confirmed else '?') if not u.power_wait else '…')
        toggle(self.flag,'positive',on and radio_allowed(s))
        self.card[0][1].set_text(describe(s,u.key,u.info))
        toggle(self.card[0][1],'positive',measurement(s,u.key,u.info)=='internet')
        for r,w in self.card[1:]:
            visible(r,bool(s.get('net')) and not confirmed)
        if s.get('net'):
            self.card[1][1].set_text(s['net'][0])
            self.card[1][1].set_tooltip_text(s['net'][0])
            self.card[2][1].set_from_pixbuf(graphic(n=level(s.get('signal')),size=40,bars=True))
            self.card[2][1].set_tooltip_text(signal(s))
            self.card[3][1].set_text(s.get('address','') if active else '—')
        paused='Поиск приостановлен'
        if u.info.get('age') is not None:
            paused+=' · %d с' % u.info['age']
        self.source.set_text(('' if confirmed else paused) if not on else 'Идёт поиск…' if u.key=='searching' else 'Устаревшие данные' if u.info.get('stale') and u.info.get('age') is not None
                             else 'Эфир · %d с' % (u.info.get('age') or 0) if u.info.get('source')=='umac' else 'Кэш драйвера' if u.info.get('cached') else '↻ Автообновление' if u.prefs.get('refresh') else '')
        origin=u.info.get('source')
        hint={'umac':'Пассивное сканирование при действующем подключении',
              'foreground':'Поиск без активного подключения',
              'timeout':'Истекло время ожидания ответа адаптера',
              'busy':'Адаптер занят', 'failed':'Поиск прерван'}.get(origin,'Нет свежих данных')
        if u.info.get('cached'):
            hint='Список из кэша драйвера'
        if u.info.get('age') is not None:
            hint+=' · Возраст списка %d с' % u.info['age']
        if u.info.get('partial'):
            hint+=' · Список неполный'
            if on and u.key!='searching' and not u.info.get('stale'):
                self.source.set_text('Неполный список')
        self.source.set_tooltip_text(hint)
        visible(self.off,bool(confirmed))
        visible(self.networks.scroll,not confirmed)
        self.resume.set_label('Отменить выключение' if not on else 'Возобновить автоподключение' if u.prefs.get('auto') else 'Снять ручную паузу')
        paused=u.info.get('manual') or (u.info.get('join_pause') and u.prefs.get('auto'))
        visible(self.resume,bool((on and paused) or (not on and not confirmed)))
        pause=pause_text(u.info)
        message=u.message if u.key not in ('ready','disabled') else ''
        self.note.set_text(pause or message)
        self.note.set_tooltip_text('\n'.join(filter(None,(pause,message))))
        visible(self.note,bool(pause or message))
        self.networks.update()

class Views:
    def __init__(self,owner):
        self.owner=owner
        self.request=self.send
        owner.ctrl.on_policy=lambda:GLib.idle_add(self.feedback)
        self.state={}
        self.saved={}
        self.key=''
        self.info={}
        self.prefs={}
        self.message=''
        self.updating=False
        self.power_wait=False
        self.busy=False
        self.dialog=None
        self.pages=[]
        self.settings={}
        theme()
        self.make(True)
        self.make(False)
        self.render()

    def make(self,compact):
        win=Gtk.Window(title='AX101 Wi-Fi' if compact else 'AX101 Wi-Fi Manager')
        win.set_icon_name('network-wireless')
        win.connect('delete-event',lambda w,e:self.hide(w))
        win.connect('key-press-event',lambda w,e:self.hide(w) if e.keyval==Gdk.KEY_Escape else False)
        panel=style(box(True,8),'ax')
        if compact:
            self.viewport=Gtk.ScrolledWindow()
            self.viewport.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
            self.viewport.set_min_content_height(260)
            self.viewport.add(panel)
            win.add(self.viewport)
        else:
            win.add(panel)
        root=put(panel,box(True,8),True)
        root.set_border_width(14)
        head=put(root,box())
        logo=put(head,Gtk.Image())
        put(head,label('AX101 Wi-Fi','heading'),True)
        put(head,label(V,'muted'))
        page=Page(self,compact)
        page.logo=logo
        self.pages.append(page)
        if compact:
            self.panel=win
            win.set_decorated(False)
            win.set_skip_taskbar_hint(True)
            win.set_type_hint(Gdk.WindowTypeHint.DIALOG)
            win.set_keep_above(True)
            win.connect('focus-out-event',lambda w,e:self.hide(w) if not self.dialog else False)
            style(panel,'popup')
            put(root,Gtk.Separator())
            put(root,page.root,True)
            put(root,Gtk.Separator())
            links=put(root,box(True,0))
            put(links,page.refresh)
            for title,sym,index in [('Сохранённые сети','user-bookmarks-symbolic',1),
                    ('Диагностика','utilities-system-monitor-symbolic',3),
                    ('Открыть полное окно','view-fullscreen-symbolic',0)]:
                put(links,button(title,lambda i=index:self.full(i),sym,True))
        else:
            self.window=win
            win.set_default_size(620,560)
            self.tabs=put(root,Gtk.Notebook(),True)
            for title,content in [('Сети',page.root),('Сохранённые сети',self.profiles()),
                                 ('Настройки',self.preferences()),('Диагностика',self.diagnostics())]:
                content.set_border_width(12)
                self.tabs.append_page(content,label(title))
            self.tabs.set_scrollable(True)
        put(root,Gtk.Separator())
        put(root,button('Выход',self.owner.quit,'application-exit-symbolic',True))
        root.show_all()

    def profiles(self):
        page=box(True,12)
        put(page,label('Сохранённые сети','strong'))
        self.known=Networks(self,True)
        put(page,self.known.scroll,True)
        row=put(page,box())
        self.user_auto=put(row,Gtk.CheckButton(label='Подключаться автоматически'),True)
        put(row,label('Приоритет','muted'))
        self.priority=put(row,Gtk.SpinButton.new_with_range(0,9,1))
        self.user_auto.connect('toggled',self.change_profile)
        self.priority.connect('value-changed',self.change_profile)
        row=put(page,box())
        row.set_homogeneous(True)
        self.connect_saved=put(row,button('Подключить',lambda:self.known.activate(self.known.chosen)),True)
        self.rekey=put(row,button('Изменить пароль',lambda:self.known.activate(self.known.chosen,True)),True)
        self.forget=put(row,button('Забыть',lambda:self.confirm(self.known.chosen,True)),True)
        self.profile_hint=put(page,label('','muted','small',clip=True))
        return page

    def preferences(self):
        page=box(True,14)
        put(page,label('Настройки Wi-Fi','strong'))
        for k,t in [('startup','Автозапуск при входе в MATE'),('auto','Автоподключение'),
                    ('refresh','Автообновление списка сетей'),('notify','Уведомления'),
                    ('remember','Сохранять сеть по умолчанию'),('external','Проверять интернет через Wi-Fi'),
                    ('switch','Менять сеть при долгом сбое интернета')]:
            row=put(page,box())
            put(row,label(t),True)
            w=put(row,Gtk.Switch())
            self.settings[k]=w
            hint={'external':PROBE_HINT,'auto':AUTO_HINT,'switch':SWITCH_HINT}.get(k)
            if hint:
                row.set_tooltip_text(hint)
                w.set_tooltip_text(hint)
            w.get_accessible().set_name(t)
            w.connect('notify::active',lambda w,p,n=k:self.preference(n,w.get_active()))
            if k=='auto':
                self.auto_status=put(page,label('','muted'))
                self.auto_status.set_line_wrap(True)
                self.auto_resume=put(page,button('Возобновить автоподключение',lambda:self.request('resume')))
        put(page,Gtk.Separator())
        note=put(page,label('Приоритет 9 — наивысший. При равном приоритете выбирается более сильный сигнал. Исправное соединение сохраняется.','muted'))
        note.set_line_wrap(True)
        self.setting_note=put(page,label('','problem',clip=True))
        return page

    def diagnostics(self):
        page=box(True,8)
        put(page,label('Диагностика','strong'))
        self.version=put(page,label('','muted'))
        self.renew=put(page,button('Обновить адрес DHCP',lambda:self.request('renew')))
        self.probe=put(page,button('Проверить интернет',lambda:self.request('check')))
        self.reports=[]
        for t,probe in [('Сохранить отчёт',False),('Сохранить отчёт с активными проверками',True)]:
            self.reports.append(put(page,button(t,lambda p=probe:self.owner.report(p))))
        put(page,button('Открыть папку отчётов',self.owner.folder))
        self.result=put(page,label('Отчёты сохраняются в домашнем каталоге.','muted'))
        self.result.set_line_wrap(True)
        self.result.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.result.set_selectable(True)
        self.result.set_max_width_chars(55)
        self.probe_note=put(page,label('',clip=True))
        return page

    def policy(self):
        view=getattr(self.owner.ctrl,'policy_view',None)
        if view is None:
            return {},False,False
        result=view(self.info.get('policy_rev',0))
        return result if isinstance(result,tuple) else ({},False,False)

    def send(self,kind,*args):
        rev=self.owner.ctrl.submit(kind,*args)
        if rev and kind=='check':
            self.clear_result('checking')
        if rev and (kind=='power_off' or kind=='preference' and args==('external',False)):
            self.clear_result(None)
        if kind in ('profile','preference','forget'):
            self.feedback()
        return rev

    def clear_result(self,status):
        # A request can sit behind a slow device read. Clear all success
        # surfaces now, without claiming that the network has changed.
        info=dict(self.info,internet=status)
        info.pop('measurement',None)
        info.pop('probe_age',None)
        busy,wait=self.busy,self.power_wait
        self.owner.message=''
        self.update('status',self.state,info,'')
        self.busy,self.power_wait=busy,wait

    def check_age(self):
        if getattr(self,'saved_until',0) and time.monotonic()>=self.saved_until:
            self.saved_until=0
            self.feedback()
        stamp=self.info.get('measurement')
        if stamp and stamp[2]=='internet' and stamp[-1] is not None:
            age=self.owner.ctrl.clock()-stamp[-1]
            if age>MAX_AGE:
                self.clear_result(None)
            elif int(age)!=self.info.get('probe_age'):
                self.info=dict(self.info,probe_age=int(age))
                self.owner.icon.set_tooltip_text(tooltip(self.state,self.key,self.info))

    def feedback(self):
        if getattr(self.owner,'exiting',False):
            return False
        edits,writing,error=self.policy()
        revision=self.info.get('policy_rev',0)
        if revision>getattr(self,'seen_policy',0):
            self.seen_policy=revision
            self.saved_until=time.monotonic()+5
        text=('Запись не подтверждена. Проверьте разрешения сетей.' if error else
              'Сохраняем изменения…' if writing else
              'Изменения сохранены.' if edits or getattr(self,'saved_until',0)>time.monotonic() else '')
        self.setting_note.set_text(text or ('Проверьте файл автозапуска' if
            self.prefs.get('startup') is None else self.message if self.key=='failed' else ''))
        self.profile_hint.set_text(text or self.message or 'Выберите сеть. Ключ заменяется после подтверждения подключения.')
        for label in (self.setting_note,self.profile_hint):
            label.set_tooltip_text(label.get_text())
            toggle(label,'problem',error or label is self.setting_note and
                   not text and bool(label.get_text()))
            toggle(label,'positive',bool(text and not writing and not error))
        return False

    def preference(self,k,value):
        if not self.updating:
            self.request('preference',k,value)

    def change_profile(self,*_):
        if not self.updating and self.known.chosen:
            self.request('profile',self.known.chosen,self.user_auto.get_active(),self.priority.get_value_as_int())

    def hide(self,w):
        w.hide()
        self.owner.ctrl.visible=self.panel.get_visible() or self.window.get_visible()
        return True

    def full(self,index=0):
        self.panel.hide()
        self.tabs.set_current_page(index)
        self.window.show_all()
        self.window.present()
        self.owner.ctrl.visible=True
        self.request('refresh')

    def popup(self,anchor=None):
        w=self.panel
        if w.get_visible():
            return self.hide(w)
        d=Gdk.Display.get_default()
        if anchor is None:
            ok,_,rect,_=self.owner.icon.get_geometry()
            if ok:
                anchor=(rect.x,rect.y,rect.width,rect.height)
            else:
                _,x,y=d.get_default_seat().get_pointer().get_position()
                anchor=(x,y,1,1)
        m=d.get_monitor_at_point(anchor[0],anchor[1]).get_workarea()
        area=(m.x,m.y,m.width,m.height)
        width=min(390,m.width)
        height=min(692,m.height-8)
        w.resize(width,height)
        w.move(*position(area,anchor,width,height))
        w.show_all()
        w.present()
        self.owner.ctrl.visible=True
        self.request('refresh')

    def on(self):
        return self.prefs.get('enabled',True)

    def can(self):
        return self.on() and not self.busy and safe(self.state)

    def switch(self,w,value):
        if self.updating:
            return False
        if not self.power_wait:
            self.power_wait=True
            self.request('power_on' if value else 'power_off')
            self.render()
        return True

    def sensitivity(self):
        if self.updating:
            return
        self.updating=True
        try:
            for p in self.pages:
                p.join.set_sensitive(bool(p.networks.allowed(p.networks.chosen)))
                p.leave.set_sensitive(bool(self.on() and safe(self.state) and
                    (self.state.get('net') or self.key in ('joining','addressing'))))
                p.refresh.set_sensitive(bool(self.can() or self.on() and not self.busy and self.state.get('net') and radio_allowed(self.state)))
                p.resume.set_sensitive(bool(self.can() or (not self.on() and not self.power_wait)))
            n=self.known.chosen
            allow,prio=self.info.get('options',{}).get(n[1],(n[2]=='wpa',0)) if n else (False,0)
            edits,_,_=self.policy()
            if 'auto' in self.settings:
                policy=edits.get('auto')
                auto=policy[2][1] if policy else self.prefs.get('auto',True)
                state=dict(self.info,prefs=dict(self.prefs,auto=auto))
                self.auto_status.set_text('Wi-Fi выключен' if not self.on() else
                    pause_text(state) or 'Автоподключение разрешено')
                paused=bool(self.info.get('manual') or auto and self.info.get('join_pause'))
                self.auto_resume.set_label('Возобновить автоподключение' if auto else 'Снять ручную паузу')
                visible(self.auto_resume,bool(self.on() and paused))
                self.auto_resume.set_sensitive(bool(self.can() and not policy))
            item=edits.get(tuple(n)) if n else None
            if item and item[1]=='profile':
                allow,prio=item[2][1:]
            deleting=bool(item and item[1]=='forget')
            self.user_auto.set_active(bool(allow and not deleting))
            self.priority.set_value(prio)
            self.user_auto.set_sensitive(bool(n and not deleting))
            self.priority.set_sensitive(bool(n and not deleting))
            self.connect_saved.set_sensitive(bool(self.known.allowed(n)))
            self.rekey.set_sensitive(bool(n and n[2]=='wpa' and self.can() and (self.known.allowed(n) or self.state.get('net')==self.known.available(n))))
            self.forget.set_sensitive(bool(n and not deleting))
            self.feedback()
            self.renew.set_sensitive(bool(self.can() and self.state.get('net')))
            self.probe.set_sensitive(bool(self.on() and (self.can() or self.key=='searching') and ready(self.state) and self.prefs.get('external',True)))
            self.reports[1].set_sensitive(bool(self.can() and ready(self.state) and not self.owner.reporting))
            self.reports[0].set_sensitive(not self.owner.reporting)
        finally:
            self.updating=False

    def render(self):
        self.updating=True
        try:
            for p in self.pages:
                p.logo.set_from_pixbuf(graphic(not self.info.get('confirmed'),measurement(self.state,self.key,self.info)=='internet',level(self.state.get('signal')),24))
                p.render()
            self.known.update()
            edits,_,_=self.policy()
            for k,w in self.settings.items():
                w.set_sensitive(self.prefs.get(k) is not None and
                    (k!='switch' or self.prefs.get('auto') and self.prefs.get('external')))
                w.set_active(bool(edits[k][2][1] if k in edits else self.prefs.get(k)))
            self.probe.set_sensitive(self.on() and self.prefs.get('external',True) and ready(self.state) and (not self.busy or self.key=='searching'))
            self.version.set_text('Tray '+V+'  ·  SMF '+self.info.get('smf','unknown'))
        finally:
            self.updating=False
        self.sensitivity()

    def update(self,key,s,info,message):
        if 'prefs' in info:
            self.info=info
            self.saved=info.get('profiles',{})
            self.prefs=info['prefs']
        if s.get('checking_radio'):
            s=dict(s,signal=None)
        self.state=s
        self.key=key
        self.power_wait=False
        self.busy=key in ('joining','addressing','searching')
        self.message=message
        status=measurement(s,key,info)
        if status is None:
            # Even a failed sample without prefs must clear the prior result.
            self.info=dict(self.info,internet=None)
            self.info.pop('probe_age',None)
        note=PROBE_TEXT.get(status)
        if not note:
            note=('Внешняя проверка выключена.' if self.on() and not self.prefs.get('external',True)
                  else PROBE_TEXT['unknown'] if ready(s) and self.on() else describe(s,key,self.info))
        self.probe_note.set_text(note)
        detail=info.get('probe_details',{}) if status not in (None,'checking') else {}
        if detail and 'service_ok' in detail:
            note+='\nОбычные сайты HTTPS — %d из %d. Службы 204 — %d из %d.'%(
                detail['web_ok'],detail['attempted']-detail['count'],detail['service_ok'],detail['count'])
            self.probe_note.set_text(note)
        self.probe_note.set_tooltip_text(note)
        toggle(self.probe_note,'positive',status=='internet')
        toggle(self.probe_note,'problem',status not in (None,'internet','unknown','checking'))
        self.render()
        self.owner.icon.set_tooltip_text(tooltip(s,key,self.info))
        if status in ('unreachable','dns_down','gateway_down','portal','portal_possible','tls_error','partial'):
            self.owner.icon.set_from_icon_name('network-error')
        else:
            self.owner.icon.set_from_pixbuf(graphic(not self.info.get('confirmed'),status=='internet',level(s.get('signal')),22))

    def parent(self):
        return self.panel if self.panel.get_visible() else self.window

    def confirm(self,n,forget=False):
        if not n:
            return
        title='Забыть открытую сеть?' if forget and n[2]=='none' else 'Забыть сеть и удалить ключи, в том числе RUN215?' if forget else 'Подключиться без шифрования?'
        d=Gtk.MessageDialog(transient_for=self.parent(),modal=True,message_type=Gtk.MessageType.QUESTION,
                            buttons=Gtk.ButtonsType.YES_NO,text=title)
        d.format_secondary_text(n[0]+' · '+n[1])
        if not forget:
            cb=Gtk.CheckButton(label='Подключаться автоматически')
            cb.set_tooltip_text(AUTO_HINT)
            pending,_,error=self.policy()
            cb.set_active(not error and tuple(n) not in pending and self.saved.get(n[1])==n
                          and self.info.get('options',{}).get(n[1],(False,0))[0])
            d.get_message_area().pack_start(cb,False,False,4)
            cb.show()
        self.dialog=d
        yes=d.run()==Gtk.ResponseType.YES
        choice=not forget and cb.get_active()
        d.destroy()
        self.dialog=None
        if yes:
            if forget:
                self.request('forget',n)
            else:
                self.request('join_open',n,choice)

    def choose_profile(self,n,choices):
        # Receive addresses and policy only. The worker revalidates the
        # exact selection against a fresh scan after the dialog closes.
        d=Gtk.Dialog(title='Выберите сохранённый профиль',
                     transient_for=self.parent(),modal=True)
        self.dialog=style(d,'ax')
        d.add_buttons('Отмена',Gtk.ResponseType.CANCEL,'Подключиться',Gtk.ResponseType.OK)
        d.set_response_sensitive(Gtk.ResponseType.OK,False)
        page=style(box(True,10),'ax','dialog')
        put(d.get_content_area(),page)
        put(page,label(n[0],'strong',clip=True))
        put(page,label('Точка доступа · '+n[1],'muted'))
        put(page,label('Профили различаются. Выбор действует один раз.'))
        pick=put(page,Gtk.ComboBoxText())
        for record in choices:
            auto,priority=self.info['options'][record[1]]
            mode='Авто' if auto else 'Вручную'
            pick.append_text(f'{record[1]} · {mode} · Приоритет {priority}')
        pick.connect('changed',lambda w:d.set_response_sensitive(
            Gtk.ResponseType.OK,0<=w.get_active()<len(choices)))
        d.show_all()
        result=d.run()
        index=pick.get_active()
        d.destroy()
        self.dialog=None
        if result==Gtk.ResponseType.OK and 0<=index<len(choices):
            self.request('join_profile',n,choices[index])

    def choose(self,n,change=False,profile=None):
        if not n or not self.can():
            return
        if n[2]=='none':
            return self.confirm(n)
        if n[2]!='wpa':
            return
        if profile is not None:
            if profile not in self.info.get('choices',{}).get(tuple(n),()):
                return
            if not change:
                return self.request('join_profile',n,profile)
        if not change and (self.saved.get(n[1])==n or tuple(n) in self.info.get('owners',{})):
            return self.request('join',n)
        choices=self.info.get('choices',{}).get(tuple(n),())
        if not change and choices:
            return self.choose_profile(n,choices)
        d=Gtk.Dialog(title='Изменить пароль' if change else 'Подключение к Wi-Fi',
                     transient_for=self.parent(),modal=True)
        self.dialog=style(d,'ax')
        d.add_buttons('Отмена',Gtk.ResponseType.CANCEL,'Подключиться',Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        d.set_response_sensitive(Gtk.ResponseType.OK,False)
        page=style(box(True,10),'ax','dialog')
        put(d.get_content_area(),page)
        put(page,label(n[0],'strong',clip=True))
        put(page,label(n[1],'muted'))
        if profile is not None:
            put(page,label('Профиль · '+profile[1],'muted'))
        e=put(page,Gtk.Entry())
        e.set_visibility(False)
        e.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        e.set_placeholder_text('Пароль WPA2, 8–63 байта')
        e.set_activates_default(True)
        e.connect('changed',lambda w:d.set_response_sensitive(Gtk.ResponseType.OK,8<=len(w.get_text().encode())<=63))
        reveal=put(page,Gtk.CheckButton(label='Показать пароль'))
        reveal.connect('toggled',lambda w:e.set_visibility(w.get_active()))
        remember=put(page,Gtk.CheckButton(label='Сохранить для автоподключения'))
        remember.set_active(change or self.prefs.get('remember',True))
        if change:
            remember.set_sensitive(False)
        d.show_all()
        if d.run()==Gtk.ResponseType.OK:
            if profile is None:
                self.request('join',n,e.get_text(),remember.get_active())
            else:
                self.request('join_profile',n,profile,e.get_text(),remember.get_active())
        e.set_text('')
        d.destroy()
        self.dialog=None
