"""One serial network worker. Only new observations can authorize an auto join."""
from axio import read_gap,radio_allowed,usable,target,command
from controller import Controller,Cancelled
import time
import hmac
import secrets
import threading
from reach import Watch,identity,MAX_AGE,SWITCH_COOLDOWN,SWITCH_WINDOW
from storage import read,write,profile_id,held,hold_path,arm,finish,sync_folder,open_entry,open_path
from desktop import Settings

LEVELS={'very weak':1,'weak':2,'good':3,'very good':4,'excellent':5}
def level(value):
    return LEVELS.get(value,0)

def safe(s):
    return (s.get('present') and s.get('abi') is True and not s.get('managed')
            and s.get('config') in ('dhcp','missing'))

def ready(s):
    return bool(safe(s) and usable(s) and not s.get('tentative'))

PROBE_TEXT={
    'checking':'Проверка интернета…',
    'temporary':'Временный сбой проверки.',
    'internet':'Системный DNS и HTTPS через iwx0 проверены.',
    'tls_error':'Ошибка защищённого соединения TLS.',
    'partial':'Доступна только часть проверенных сайтов.',
    'portal':'Требуется авторизация в браузере.',
    'portal_possible':'Возможно, сеть требует входа через браузер.',
    'other_route':'Внешний маршрут проходит через другой интерфейс или недоступен.',
    'offline':'Нет подтверждённого адреса и маршрута.',
    'unreachable':'Оба адреса проверки интернета недоступны.',
    'dns_down':'Серверы DNS не вернули адреса.',
    'gateway_down':'Адрес шлюза не разрешён.',
    'unknown':'Доступ в интернет не подтверждён.'}

def measurement(s,key,info):
    prefs=info.get('prefs',{})
    if (not ready(s) or not prefs.get('enabled',True) or not prefs.get('external',True)
            or (s.get('survey') or {}).get('disabled') or key in
            ('joining','addressing','failed','lost','off','disabled','unavailable')):
        return None
    status=info.get('internet')
    stamp=info.get('measurement')
    if stamp and (stamp[0]!=identity(s) or stamp[2]!=status):
        return None
    if info.get('probe_age',0)>MAX_AGE:
        return None
    return status

def candidates(aps,saved,options,last,penalties,now,granted=None):
    choices=[]
    for a in aps:
        n=a['net']
        if saved.get(n[1])!=n or (n[2]!='wpa' and (granted or {}).get(n[1])!=n):
            continue
        allow,priority=options[n[1]]
        if not allow or penalties.get(tuple(n),(0,0))[1]>now:
            continue
        choices.append((-priority,-level(a.get('signal')),-a.get('strength',0),n[1]!=last,n))
    return [v[-1] for v in sorted(choices)]

class Manager(Controller):
    """Use RC3's join, lease guard, late notification and cancel contracts."""
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.settings=Settings(self.profiles)
        self.prefs=self.settings.values
        # The network slot may be superseded by OFF. Settings cannot.
        self.policy_lock=threading.Lock()
        self.edits={}
        self.writing=None
        self.revision=self.selection=self.auto_revision=0
        self.command_trace=None
        self.changed={}
        self.overlay={}
        self.ack=0
        self.sync_needed=False
        self.clear_auto_pause=self.forgot=False
        self.session=self.profiles.new/'policy-session'
        self.unsafe=False
        self.errors=set(self.profiles.new.glob('hold-*'))
        self.on_policy=lambda:None
        if held(self.session):
            # Previous exit without a flush. Unknown final intent cannot
            # authorize an automatic join. Keep all profiles and keys.
            try:
                for path in self.profiles.new.glob('*.open'):
                    if len(path.stem)==64:
                        arm(hold_path(self.profiles.new,path.stem))
                arm(hold_path(self.profiles.new,'auto'))
                self.errors.update(self.profiles.new.glob('hold-*'))
            except (OSError,ValueError):
                self.unsafe=True
            self.prefs['auto']=False
        self.visible=False
        self.aps=[]
        self.scan_time=None
        self.scan_due=0
        self.scanning=False
        self.cached=False
        self.stale=True
        self.penalties={}
        self.last_good=None
        self.last_radio=None
        self.losses=0
        self.unusable_since=None
        self.power_confirmed=False
        self.power_marker=self.profiles.new/'radio-off-pending'
        if held(self.power_marker):
            self.prefs['enabled']=False
        self.off_failed=False
        self.off_pending=not self.prefs['enabled']
        self.smf='unknown'
        self.smf_due=0
        self.watch=Watch(self.clock)
        self.path_spent=self.path_suspect=self.path_verify=self.path_seen=None
        self.path_due=self.path_revision=0
        self.route_issue=None
        self.boot_pending=None
        self.repair_sample=None
        self.binding=self.start_binding=None
        self.restore_sample=None
        self.binding_secret=secrets.token_bytes(32)
        self.failed_assoc={}
        self.last_assoc=self.profiles.new/'assoc217'
        # A recently exhausted target may also be the strongest AP at
        # next login. This hint can only reorder otherwise eligible WPA.
        try:
            token,when=read(self.last_assoc).split()
            age=time.time()-int(when)
            if 0<=age<300:
                for n in self.profiles.all().values():
                    if n[2]=='wpa' and profile_id(n)==token:
                        self.failed_assoc[tuple(n)]=self.clock()+300-age
        except (ValueError,TypeError,OSError,KeyError):
            pass
        self.switch_from=None
        self.verifying=None
        self.switch_due=0
        self.ticket_file=self.profiles.new/'switch217'
        try:
            stamp=int(read(self.ticket_file))
            self.switch_due=self.clock()+max(0,min(SWITCH_COOLDOWN,stamp+SWITCH_COOLDOWN-time.time()))
        except FileNotFoundError:
            pass
        except (ValueError,OSError):
            self.switch_due=float('inf')
        self.switch_used=False
        self.source='unknown'
        self.partial=False
        self.scan_reason='auto'
        self.repair_due=0
        self.repair_run=None
        self.repairs=0
        self.fallback=None
        self.faults=None
        self.radio_retry=0
        self.manual_check=None
        self.empty_rounds=0
        self.next_try=0
        self.open_request=self.portal_run=None
        self.recent=None
        self.join_pause=None
        self.selected_profile=None
        self.open_choice=None
        self.saved_attempt=False

        self.first_path=self.profiles.new/'.initial-wpa'
        self.at_start=self.first_path.exists()
        self.direct_scope=None

    def forget_first(self):
        self.at_start=False
        try:
            self.first_path.unlink()
            sync_folder(self.profiles.new)
        except FileNotFoundError:
            pass
        except OSError:
            self.log('save_failed',phase='boot_bind')

    def first_id(self,s,net,tag):
        from storage import mark
        policy=self.file_meta([self.profiles.new/'manual-off',self.settings.path,
                               self.profiles._revoked(net)])
        return mark(tag,[self.boot,'iwx0',net,self.profile_meta(net),policy,
                         s.get('agent_id'),s.get('primary'),s.get('fw_faults'),s.get('fw_file')])

    def note_first(self,s,net,consent,started):
        """Write intent before WPA. Never store a PMK, an address or a DHCP capability."""
        import json
        tag=secrets.token_hex(16)
        try:
            write(self.first_path,json.dumps([tag,started,self.first_id(s,net,tag)]))
            sync_folder(self.profiles.new)
        except OSError:
            self.log('save_failed',phase='boot_bind')
            self.forget_first()
            return
        consent['observation']=tag

    def pick_first(self,g):
        """Reconcile a lost radio/bind reply, without issuing any radio command.
        Return True while the normal automatic selector must remain idle.
        """
        import json,math,re
        from controller import JoinPlan,TICKET_LIFETIME
        from priv import generation
        def retire():
            self.forget_first()
            return False
        try:
            tag,started,origin=json.loads(read(self.first_path))
            if (not isinstance(tag,str) or not re.fullmatch('[a-f0-9]{32}',tag)
                    or not isinstance(origin,str) or not re.fullmatch('[a-f0-9]{64}',origin)
                    or type(started) not in (int,float) or not math.isfinite(started)
                    or not 0<=self.clock()-started<TICKET_LIFETIME
                    or self.guard_error or not self.boot or self.boot=='0'*12
                    or not self.prefs['enabled'] or not self.prefs['auto']
                    or self.profiles.manual() or self.policy_busy() or self.blocked
                    or self.revision!=self.auto_revision or self.pending is not None
                    or (self.pending_lease or {}).get('client')):
                return retire()
            s=self.sample(g)
            net=s.get('net')
            if (s.get('epoch') not in (None,0,1) or s.get('duplicate_flag')
                    or s.get('client_unsafe') or s.get('other_default')
                    or s.get('config') in ('conflict','disabled','static')
                    or (s.get('survey') or {}).get('disabled') or s.get('leaving')
                    or s.get('managed') and not s.get('rcs',{}).get('nwam')):
                return retire()
            if read_gap(s) or not net and s.get('epoch')==0:
                # A missing read or a port still authenticating cannot spend
                # the receipt, cause an immediate second WPA, or reset TTL.
                self.period=1
                self.publish(g,'unavailable' if read_gap(s) else 'joining',s)
                return True
            if (not net or net[2]!='wpa' or not safe(s) or generation(s)[0]!=1
                    or not s.get('started_ns') or not s.get('agent_id')
                    or s.get('port_valid') is not True or not s.get('unconfirmed')
                    or (self.pending_lease or {}).get('client') or s.get('config')!='dhcp'
                    or self.first_id(s,net,tag)!=origin or self.permitted_owner(s)!=net):
                return retire()
            pmk=self.profiles.get(net)
            if not pmk:
                return retire()
        except (OSError,ValueError,TypeError,KeyError,OverflowError):
            return retire()
        def permitted():
            try:
                return (self.valid(g) and self.revision==self.auto_revision and not self.policy_busy()
                    and self.pending is None and self.prefs['enabled'] and self.prefs['auto']
                    and not self.profiles.manual() and not self.blocked
                    and 0<=self.clock()-started<TICKET_LIFETIME
                    and not held(hold_path(self.profiles.new,net))
                    and self.first_id(s,net,tag)==origin and self.permitted_owner(s)==net
                    and hmac.compare_digest(self.profiles.get(net),pmk))
            except (OSError,ValueError,TypeError,KeyError):
                return False
        if not permitted():
            return retire()
        plan=JoinPlan(net,True,True,net,pmk,False,True,True,[0,0],started)
        plan.witness=dict(boot_ticket='resume',observation=tag)
        plan.pre_client=(s['agent_id'],s['primary'],s['dhcp_sent'])
        plan.observed=generation(s)
        plan.radio_at,plan.boot=started,self.boot
        if not plan.continuous(s,self.boot):
            return retire()
        self.start_target=permitted
        self.joining=True
        try:
            self.complete_join(g,s,plan)
            if self.valid(g):
                self.forget_first()
            return True
        finally:
            self.binding_until=self.start_target=self.departure=None
            self.joining=False
            self.temporary_entry=self.witnessed_entry=False

    def clear_join_pause(self):
        # This scope owns only a failed interactive join. Never clear manual-off.
        if self.join_pause:
            self.blocked=False
            self.join_pause=None
            self.next_try=self.scan_due=0

    def reserve_intent(self,path):
        # A SIGKILL can arrive before either worker runs. Make denial
        # visible at acceptance. No fsync or wait for the other worker
        # under cv. The writer syncs the directory before any change.
        import os
        try:
            fd=os.open(str(path),os.O_EXCL|os.O_CREAT|os.O_WRONLY,0o600)
            os.close(fd)
        except FileExistsError:
            pass
        except OSError:
            self.unsafe=True
            self.prefs['auto']=False
            self.log('save_failed')

    def _enqueue(self,kind,args):
        # cv protects only in-memory data. Neither fsync nor a network
        # call runs under this lock. Coalesce only edits to the same item.
        key=args[0] if kind=='preference' else tuple(args[0])
        earlier=self.edits.get(key)
        if earlier is None and self.writing and key==self.writing[0]:
            earlier=self.writing[1]
        if earlier and earlier[1]=='forget':
            return
        if kind=='revoke' and earlier and earlier[1]=='profile':
            kind,args='profile',(args[0],False,earlier[2][2])
        # Reinsertion keeps surviving edits in revision order. A newer
        # coalesced choice cannot acknowledge a still pending other key.
        self.reserve_intent(self.session)
        self.edits.pop(key,None)
        self.revision+=1
        self.changed[key]=self.revision
        self.overlay[key]=self.edits[key]=(self.revision,kind,args)
        self.sync_needed=True
        if self.pending is None:
            self.pending=('sync',())
        self.cv.notify_all()
        return self.revision

    def policy_view(self,shown):
        with self.cv:
            # Do not let a refresh overwrite a click whose disk state was
            # sampled before the commit, even if the writer has since exited.
            overlay={k:v for k,v in self.overlay.items() if v[0]>shown}
            return overlay,bool(self.writing or self.edits),bool(self.errors or self.unsafe)

    def policy_busy(self):
        with self.cv:
            return bool(self.writing or self.edits or self.unsafe)

    def _store(self,kind,args):
        # Serialize with late authenticated saves, never with OFF or GTK.
        # Deny before mutation. A failed replace, unlink or verification
        # leaves the marker in force even across process restarts.
        key=args[0]
        if kind=='preference' and (key not in self.prefs or key=='enabled'):
            raise ValueError('preference')
        path=hold_path(self.profiles.new,key)
        try:
            arm(path)
            if kind=='preference':
                self.settings.set(*args)
            elif kind=='forget':
                self.profiles.forget(key)
                if (key[2]=='none' and held(open_path(self.profiles.new,key)) or
                        key[2]=='wpa' and self.profiles.all().get(key[1])==key):
                    raise OSError('forget readback')
                if key[2]=='wpa':
                    self.settings.profile(key,(True,0))
                    sync_folder(self.profiles.old)
            else:
                saved=self.profiles.displayed().get(key[1])==key
                if kind=='revoke':
                    if held(open_path(self.profiles.new,key)):
                        priority=open_entry(open_path(self.profiles.new,key))[2]
                        self.settings.profile(key,(False,priority))
                else:
                    if kind=='profile' and not saved:
                        raise ValueError('missing profile')
                    if kind=='consent' and self.profiles.displayed().get(key[1],key)!=key:
                        raise ValueError('profile conflict')
                    self.settings.profile(key,args[1:])
            finish(path)
        except Exception:
            if kind=='preference' and key in ('auto','external','switch'):
                self.prefs[key]=False
            try:
                arm(path)
            except Exception:
                self.unsafe=True
                self.prefs['auto']=False
            with self.cv:
                self.errors.add(path)
            raise
        with self.cv:
            self.errors.discard(path)

    def policy_worker(self):
        while True:
            with self.cv:
                self.cv.wait_for(lambda:self.closed or self.edits)
                if not self.edits:
                    return
                key=next(iter(self.edits))
                rev,kind,args=item=self.edits.pop(key)
                self.writing=(key,item)
            try:
                self.log('preference',phase='requested',action=kind,policy_rev=rev)
                with self.policy_lock:
                    try:
                        arm(self.session)
                    except (OSError,ValueError):
                        self.unsafe=True
                        self.prefs['auto']=False
                        raise
                    self._store(kind,args)
                self.log('preference',phase='confirmed',action=args[0] if kind=='preference' else kind,
                         policy_rev=rev,auto=self.prefs['auto'],switch=self.prefs['switch'],
                         enabled=self.prefs['enabled'])
                with self.cv:
                    self.clear_auto_pause |= kind=='preference' and args==('auto',True)
                    self.forgot |= kind=='forget'
            except Exception as e:
                self.log('save_failed',exc=type(e).__name__)
            finally:
                with self.cv:
                    self.ack=max(self.ack,rev)
                    self.writing=None
                    # A clean idle worker must not resemble a lost revoke
                    # after a forced MATE shutdown. Remove only when the
                    # whole batch has its own durable per-key disposition.
                    if not self.edits and not self.unsafe:
                        try:
                            self.session.unlink(missing_ok=True)
                        except OSError:
                            self.unsafe=True
                            self.prefs['auto']=False
                    self.cv.notify_all()
                try:
                    sync_folder(self.profiles.new)
                except OSError:
                    self.unsafe=True
                    self.prefs['auto']=False
                    self.log('save_failed')
                try:
                    self.on_policy()
                except Exception:
                    self.log('ui_error')

    def prepare_work(self):
        # ON and auto-selection wait for committed policy. OFF and leave
        # take priority even if the settings writer is still working.
        self.cv.wait_for(lambda:self.closed or not (self.writing or self.edits)
                         or self.pending and self.pending[0] in ('power_off','leave'))
        if self.pending and self.pending[0]=='sync':
            self.sync_needed=False
            self.seq+=1

    def completed_work(self):
        if not self.closed and self.sync_needed and not self.pending:
            self.pending=('sync',())
        self.cv.notify_all()

    def worker(self):
        writer=threading.Thread(target=self.policy_worker,name='ax101-settings',daemon=False)
        writer.start()
        try:
            super().worker()
        finally:
            self.close()
            writer.join()
            if not self.unsafe and held(self.session):
                try:
                    finish(self.session)
                except OSError:
                    self.log('save_failed')

    def close(self):
        super().close()
        self.watch.cancel.set()

    def save_key(self,g,owner,pmk):
        with self.policy_lock:
            self.guard(g)
            if (self.changed.get(tuple(owner),0)>self.selection or
                    self.start_target and not self.start_target()):
                raise ValueError('superseded')
            super().save_key(g,owner,pmk)

    def save_consent(self,g,net,allow):
        with self.policy_lock:
            self.guard(g)
            if self.changed.get(tuple(net),0)>self.selection:
                return
            try:
                self._store('consent',(net,allow,self.settings.profile(net)[1]))
            except (ValueError,OSError):
                self.log('save_failed',op=g)

    def submit(self,kind,*args):
        with self.cv:
            if self.closed:
                return
            if kind=='renew' and (self.joining or self.binding_until is not None or
                    self.pending and self.pending[0] in ('join','join_profile','join_open','renew')):
                # The worker already owns one acquisition. Do not increment
                # seq, cancel the watched helper or schedule another exchange.
                return
            if kind=='power_off':
                self.reserve_intent(self.power_marker)
            if kind in ('power_off','leave') or kind=='preference' and args==('external',False):
                self.watch.cancel.set()
            if kind in ('preference','profile','forget'):
                return self._enqueue(kind,args)
            if kind=='join_open' and len(args)==2 and args[1] is False and args[0][2]=='none':
                # The explicit denial stands even if the join itself loses
                # arbitration to an already queued OFF, leave or scan.
                self._enqueue('revoke',args[:1])
            if (kind=='check' and self.scanning and not self.joining and
                    (not self.pending or self.pending[0]=='sync') and
                    self.prefs['enabled'] and self.prefs['external']):
                # Cancel the outstanding helper by closing its watch pipe.
                # A new status sample must precede the manual measurement.
                self.seq+=1
                self.watch.cancel.set()
                self.pending=('check',())
                self.cv.notify_all()
                return True
            busy=self.active and self.active[0] not in ('poll','sync')
            if self.pending and self.pending[0] in ('power_off','leave') and kind!='power_off':
                return
            if kind=='check' and self.pending and self.pending[0]=='sync' and not (busy or self.joining or self.scanning):
                self.pending=None
            if kind in ('scan','check','refresh') and (self.pending or busy or self.joining or self.scanning):
                return
            if kind=='refresh' and self.active:
                self.scan_due=0
                return
            if kind=='scan' and self.clock()<getattr(self,'click_limit',0):
                return
            if kind=='scan':
                self.click_limit=self.clock()+2
            if kind in ('join','join_profile','join_open') and self.pending and self.pending[0]=='sync' and not busy and not self.joining:
                self.pending=None
            manual_joins=('join','join_profile')
            if kind in manual_joins and self.pending and self.pending[0] in manual_joins:
                if self.policy_busy():
                    return
                self.selection=self.revision
                return super().submit(kind,*args)
            if (kind in manual_joins and self.active and
                    (self.active[0] in manual_joins or self.binding_until is not None or
                     self.joining and (self.pending_lease or {}).get('boot_bound'))):
                # New intent supersedes an in-flight manual choice. The
                # single worker still serializes the helper and its receipt.
                if (self.pending or self.active==(kind,args) or self.policy_busy()):
                    return
                self.selection=self.revision
                return super().submit(kind,*args)
            if kind not in ('power_off','leave','power_on') and (self.pending or busy or self.joining):
                return
            if kind in ('join','join_profile','join_open'):
                self.selection=self.revision
            return super().submit(kind,*args)

    def publish(self,g,key,s,**extra):
        self.guard(g)
        if self.command_trace is not None:
            self.command_trace['outcome']=key
            self.command_trace['state']=s
        manual=self.profiles.manual()
        if (manual and self.joining and key in ('ready','unsaved') and ready(s)
                and getattr(self,'manual_entry',None)==s.get('net')
                and self.manual_revision==self.pause_revision()):
            # Keep a previous explicit disconnect durable across a failed or
            # cancelled join, including process exit during authentication.
            self.profiles.manual(False)
            manual=False
        if self.prefs['enabled'] and ready(s):
            self.healthy(s)
        extra['policy_rev']=self.ack
        saved=self.profiles.displayed(extra.get('profiles'))
        profile_opts={k:self.settings.profile(v) for k,v in saved.items()}
        age=None if self.scan_time is None else int(self.clock()-self.scan_time)
        if age is not None and age>120:
            self.aps=[]
            self.stale=True
        supported=bool(s.get('survey'))
        self.watch.tick(s,bool(supported and self.prefs['enabled'] and self.prefs['external']
                             and ready(s) and not s['survey'].get('disabled') and key not in ('joining','addressing','lost','failed')),self.log)
        if key=='addressing' and self.open_request is not None:
            op,target=self.open_request
            self.open_request=None
            if g==op and s.get('net')==target and s.get('port_valid') and s.get('started_ns'):
                self.portal_run=(tuple(target),s['epoch'],s['started_ns'])
                if self.open_choice is not None:
                    self.save_consent(g,target,self.open_choice)
                    saved=self.profiles.displayed()
                    profile_opts={k:self.settings.profile(v) for k,v in saved.items()}
        if self.portal_run:
            run=(tuple(s.get('net') or ()),s.get('epoch'),s.get('started_ns'))
            if (s.get('present') and run!=self.portal_run) or not self.prefs['enabled']:
                self.portal_run=None
            elif (run==self.portal_run and ready(s) and self.watch.key==identity(s)
                    and self.watch.status in ('portal','internet')):
                if self.watch.status=='portal' and self.prefs['external']:
                    extra['launch_portal']=True
                self.portal_run=None
        if self.manual_check is not None:
            if self.manual_check!=(self.watch.key,self.watch.ticket):
                self.manual_check=None
            elif not self.watch.busy and key=='status':
                extra['checks']={'probe':self.watch.status}
                key='checked'
                self.manual_check=None
        if key=='checked' and extra.get('checks',{}).get('probe')=='temporary':
            extra['checks']['probe']='unknown'
        if self.verifying and key not in ('joining','addressing'):
            if s.get('net')!=self.verifying or not self.prefs['external']:
                self.log('switch',op=g,state=s,phase='unconfirmed')
                self.verifying=None
            elif self.watch.key and not self.watch.busy and self.watch.last is not None:
                self.log('switch',op=g,state=s,phase=self.watch.status)
                if self.watch.status!='temporary':
                    self.verifying=None
        if self.watch.key and self.watch.last is not None:
            extra['probe_age']=max(0,int(self.clock()-self.watch.last))
        extra['probe_details']=self.watch.details.copy()
        if self.watch.status=='internet':
            self.switch_used=False
        extra.update(measurement=self.watch.stamp(),internet=self.watch.status if self.watch.key else None,source=self.source)
        owners,choices=self.profiles.resolve(self.aps,saved)
        extra.update(profiles=saved,owners=owners,choices=choices,options=profile_opts,manual=manual,join_pause=self.join_pause,
                     prefs=self.prefs.copy(),aps=self.aps,stale=self.stale or age is None or age>45,
                     age=age,cached=self.cached,partial=self.partial,confirmed=self.power_confirmed,smf=self.smf)
        super().publish(g,key,s,**extra)

    def pause_revision(self):
        return self.file_meta([self.profiles.new/'manual-off'])

    def connect(self,g,s,net,password=None,remember=False,auto=False):
        self.auto_revision=self.revision
        self.manual_entry=None if auto else net
        self.manual_revision=self.pause_revision()
        self.direct_scope=self.direct_client=None
        try:
            # Snapshot the explicit choice, including the current pause state.
            # Do not persist, clear pause or grant background work on its behalf.
            if not auto and net and net[2]=='wpa':
                self.direct_scope=(g,self.boot,self.revision,tuple(net),self.profiles.manual(),
                                   self.manual_revision)
            return super().connect(g,s,net,password,remember,auto)
        finally:
            self.direct_scope=self.manual_entry=self.direct_client=None

    def choice_active(self,s,entry=None):
        # A manual pause suppresses automatic work. An explicitly selected,
        # witnessed first WPA port can finish only its own current acquisition.
        if entry is None:
            return not self.profiles.manual()
        if entry is not getattr(self,'direct_scope',None):
            return False
        g,boot,rev,net,paused,version=entry
        return bool(self.joining and self.witnessed_entry
            and self.valid(g) and self.boot==boot and self.revision==rev==self.auto_revision
            and self.manual_entry==s.get('net') and tuple(s.get('net') or ())==net
            and s.get('epoch')==1 and s.get('port_valid') is True
            and self.start_target and self.start_target() and self.profiles.manual()==paused
            and version==self.pause_revision())

    def open_grants(self):
        if (self.source not in ('foreground','umac') or self.partial or self.cached or self.stale or self.scan_time is None or
                not 0<=self.clock()-self.scan_time<=45 or self.policy_busy()):
            return {}
        return self.profiles.granted(self.aps)

    def permit_open(self,net):
        return bool(not self.policy_busy() and self.prefs['enabled'] and self.prefs['auto'] and not self.profiles.manual()
                    and self.fresh(net) and self.open_grants().get(net[1])==net)

    def start_check(self,g,net,owner,pmk,auto,saved=True):
        # A scan is mandatory at selection and dispatch. A changed
        # profile invalidates START even after the port was authorized.
        def metadata():
            return (self.profile_meta(owner),self.profile_meta(net),self.pause_revision(),
                    self.file_meta([self.profiles._revoked(n) for n in (owner,net)]))
        original_meta=metadata()
        def still_selected():
            try:
                return (self.valid(g) and self.revision==self.auto_revision
                        and not self.policy_busy() and self.prefs['enabled']
                        and metadata()==original_meta
                        and not any(held(hold_path(self.profiles.new,n)) for n in (owner,net))
                        and (not saved and net==owner and not auto and self.selected_profile is None
                             or self.same_profile(net,owner,pmk,auto,saved)))
            except (OSError,ValueError,TypeError,AttributeError,KeyError):
                return False
        return still_selected

    def permit_profile(self,net,owner,pmk,auto,saved):
        # Re-read after the joining notification. A revoked, stale or
        # changed binding cannot authorize even the first WPA command.
        if not saved and owner==net and not auto:
            return True
        return self.fresh(net) and self.same_profile(net,owner,pmk,auto,saved)

    def same_profile(self,net,owner,pmk,auto,saved):
        owners,choices=self.profiles.resolve(self.aps,self.profiles.all())
        if self.selected_profile is not None:
            if auto or owner!=self.selected_profile or owner not in choices.get(tuple(net),()):
                return False
        elif owners.get(tuple(net))!=owner:
            return False
        if auto and (self.policy_busy() or not self.prefs['auto'] or self.profiles.manual() or
                     not self.settings.profile(owner)[0]):
            return False
        return not saved or hmac.compare_digest(self.profiles.get(owner),pmk)

    def profile_for(self,net):
        if self.selected_profile is not None:
            return self.selected_profile
        if not self.fresh(net):
            return net
        return self.profiles.owners(self.aps,self.profiles.all()).get(tuple(net),net)

    def options(self):
        saved=self.profiles.all()
        owners=self.profiles.owners(self.aps,saved)
        allowed={n[1]:list(n) for n in owners}
        prefs={n[1]:self.settings.profile(v) for n,v in owners.items()}
        for key,n in self.open_grants().items():
            allowed[key]=n
            prefs[key]=self.settings.profile(n)
        return allowed,prefs

    @staticmethod
    def radio_key(s):
        return (tuple(s.get('net') or ()),s.get('epoch'),s.get('started_ns'),
                s.get('stops'),s.get('fw_faults'),s.get('fw_file'))

    def key_tag(self,pmk):
        # Ephemeral comparison only. Never persist a PMK or a verifier here.
        return hmac.digest(self.binding_secret,pmk.encode('ascii'),'sha256')

    def authorized(self,s,owner,pmk,starting=False):
        net=s['net']
        if net==owner:
            return
        if not (self.fresh(net) and self.revision==self.auto_revision and
                self.prefs['enabled'] and not self.policy_busy() and
                self.settings.profile(owner)[0]):
            return
        grant=(self.radio_key(s),tuple(owner),self.key_tag(pmk),
               self.clock()+120,self.revision)
        if not self.bound_owner(s,grant):
            return
        if starting:
            # Only permit retirement of our pending request. This is not
            # an ARP repair grant, and grants no right to re-associate.
            self.start_binding=grant
        else:
            self.binding=grant
            self.start_binding=None

    def bound_owner(self,s,grant=None):
        # resolve() is authoritative. A name match or later observation cannot
        # create a grant. Even equivalent duplicate owners are insufficient.
        grant=grant or self.binding
        if not grant:
            return None
        radio,profile,tag,until,rev=grant
        net=s.get('net')
        owner=list(profile)
        if (self.radio_key(s)!=radio or self.clock()>=until or not self.fresh(net)
                or self.source not in ('foreground','umac') or self.cached or self.partial
                or self.changed.get(profile,0)>rev or self.changed.get(tuple(net),0)>rev
                or self.policy_busy() or self.profiles.manual() or not self.prefs['enabled']):
            return None
        try:
            owners,choices=self.profiles.resolve(self.aps,self.profiles.all())
            if (owners.get(tuple(net))==owner and choices.get(tuple(net))==(owner,)
                    and self.settings.profile(owner)[0]
                    and hmac.compare_digest(self.key_tag(self.profiles.get(owner)),tag)):
                return owner
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            pass
        return None

    def permitted_owner(self,s):
        net=s.get('net')
        if not net or net[2]!='wpa':
            return None
        if self.binding and self.radio_key(s)==self.binding[0]:
            return self.bound_owner(s)
        if self.profiles.all().get(net[1])==net and self.settings.profile(net)[0]:
            return net
        return None

    def previous_owner(self,net):
        # No scan or short-lived association grant is recreated here.
        inventory,complete=self.profiles._inventory()
        if not complete or net[2]!='wpa':
            return None
        owner=inventory.get(net[1])
        if owner is not None:
            return owner if owner==net else None
        matches=[v for v in inventory.values() if v[::2]==net[::2]]
        if len(matches)==1 and not held(self.profiles._revoked(net)):
            return matches[0]
        return None

    def profile_meta(self,owner):
        name=owner[1].replace(':','-')+'.json'
        return self.file_meta((self.profiles.new/name,self.profiles.old/name,
                               self.profiles.new/(profile_id(owner)+'.prefs')))

    @staticmethod
    def file_meta(paths):
        meta=[]
        for path in paths:
            try:
                st=path.lstat()
                meta.append((st.st_dev,st.st_ino,st.st_ctime_ns,st.st_mtime_ns))
            except FileNotFoundError:
                meta.append(None)
        return meta

    def owner_stamp(self,s,salt,previous=False):
        """Short-lived receipt for a verified source, never for a new AP."""
        from storage import mark
        if previous:
            owner=self.previous_owner(s['net'])
            if not owner or not self.settings.profile(owner)[0]:
                return None
        else:
            owner=self.permitted_owner(s)
            if self.start_binding and self.radio_key(s)==self.start_binding[0]:
                owner=self.bound_owner(s,self.start_binding)
        if owner:
            return mark(salt,(self.radio_key(s),owner,self.profile_meta(owner)))

    def exit_stamp(self,s,salt):
        """Proof of origin for exit to WPA only. No restoration or entry rights."""
        from storage import mark,profile_policy
        net=s['net']
        try:
            if self.policy_busy() or held(hold_path(self.profiles.new,net)):
                return None
            if net[2]=='none':
                path=open_path(self.profiles.new,net)
                if self.profiles.displayed().get(net[1])!=net or open_entry(path)[0]!=net:
                    return None
                meta=self.file_meta([path])
            else:
                owner=self.previous_owner(net)
                if (not owner or held(hold_path(self.profiles.new,owner)) or
                        profile_policy(self.profiles.new,owner)[0]):
                    return None
                meta=self.profile_meta(owner)
            return mark(salt,('exit',self.radio_key(s),meta))
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            return None

    def session_stamp(self,s,salt):
        """Bind an explicit port to the exact policy at START, never a secret."""
        from storage import mark
        net=s['net']
        try:
            if net[2]!='wpa' or self.policy_busy():
                return None
            inventory,complete=self.profiles._inventory()
            if not complete or inventory.get(net[1],net)!=net:
                return None
            group=[inventory[k] for k in sorted(inventory)
                   if inventory[k][::2]==net[::2] and k!=net[1]]
            scope=[]
            for member in [net]+group:
                if held(self.profiles._revoked(member)) or held(hold_path(self.profiles.new,member)):
                    return None
                scope.append((member,self.profile_meta(member)))
            return mark(salt,('session-exit',self.radio_key(s),scope))
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            return None

    def matches_exit(self,s,c):
        return bool(c.get('exit') and (self.exit_stamp(s,c['salt'])==c['exit'] or
                    self.session_stamp(s,c['salt'])==c['exit']))

    def exit_allowed(self,s,c,destination):
        if c.get('exit'):
            return bool(destination and destination[2]=='wpa' and destination!=s['net']
                        and not c['origin'] and self.matches_exit(s,c))
        return bool(c['origin'] and self.owner_stamp(s,c['salt'],previous=True)==c['origin'])

    def original_client(self,s,c):
        try:
            return bool(not c['lost'] and not c.get('reboot') and c['origin']
                        and self.exit_allowed(s,c,None))
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            return False

    def recall_port(self,s):
        # A restarted Tray can recover the *exact* observed on-air
        # identity without persisting it and without granting re-entry.
        # An absent port, even with a matching ESS, is insufficient.
        from storage import mark,same_run
        from priv import controllable
        guard=self.pending_lease or {}
        c=guard.get('client')
        if (self.previous_port or not c or not guard.get('confirmed') or not guard.get('issued')
                or c['lost'] or not (c['origin'] or c.get('exit')) or c.get('reboot') or self.guard_error
                or not self.boot or self.boot=='000000000000' or not usable(s)
                or not same_run(guard,s,self.boot) or not controllable(s,allow_open=bool(c.get('exit')))
                or mark(guard['salt'],s['net'])!=guard['target']
                or self.profiles.manual() or self.policy_busy() or not self.prefs['enabled']):
            return
        try:
            if ((c['origin'] and self.owner_stamp(s,c['salt'],previous=True)==c['origin'])
                    or self.matches_exit(s,c)):
                self.previous_port=s['net']
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            return

    def move_ticket(self,s,*,entry=None):
        if not self.choice_active(s,entry) or self.policy_busy() or self.pending or not self.prefs['enabled']:
            return None
        salt=secrets.token_hex(32)
        client=(self.pending_lease or {}).get('client') or {}
        if entry is not None and not client.get('origin') and self.direct_bound(s,client,entry):
            # In memory only, even when the profile was never saved. Never
            # serialize this ticket, restore a source or authorize a later join.
            return dict(direct_scope=entry,direct_client=self.direct_client,at=self.clock())
        if client.get('exit'):
            return None
        stamp=self.owner_stamp(s,salt)
        if stamp:
            result=dict(salt=salt,stamp=stamp,at=self.clock(),spent=False)
            if entry is not None:
                result['direct_scope']=entry
            return result
        return None

    def move_target(self,net,owner,pmk,saved):
        if (self.pending or self.policy_busy() or self.revision!=self.auto_revision
                or self.start_target and not self.start_target()
                or not self.prefs['enabled'] or not self.fresh(net)):
            return False
        if any(a['net'][1]==net[1] and (a['net']!=net or a.get('psk',True) is not True)
               for a in self.aps):
            return False
        try:
            return self.permit_profile(net,owner,pmk,False,saved)
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            return False

    def direct_bound(self,s,c,entry):
        return bool(entry is not None and not c.get('lost') and not c.get('reboot')
                and c.get('stamp') and self.choice_active(s,entry)
                and self.direct_client==(self.radio_key(s),c['stamp']))

    def source_authorized(self,s,ticket):
        try:
            if 'direct_client' in ticket:
                return bool(ticket.get('direct_scope') is not None
                        and self.choice_active(s,ticket['direct_scope'])
                        and ticket['direct_client'] is self.direct_client and self.direct_client
                        and self.radio_key(s)==self.direct_client[0] and self.prefs['enabled']
                        and not self.policy_busy() and not self.pending and not self.closed
                        and 0<=self.clock()-ticket['at']<=30)
            return bool(self.prefs['enabled'] and self.choice_active(s,ticket.get('direct_scope'))
                        and not self.policy_busy() and not self.pending and not self.closed
                        and 0<=self.clock()-ticket['at']<=90 and ticket['stamp']
                        and self.owner_stamp(s,ticket['salt'])==ticket['stamp'])
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            return False

    def remember_next_port(self,g,s,net):
        # A crash after WPA but before START must not carry the old spent
        # budget into a new, empty RUN. This is never permission to DROP.
        from storage import save_guard
        self.guard(g)
        salt=secrets.token_hex(32)
        stamp=self.owner_stamp(dict(net=net),salt)
        if not stamp:
            return
        t=dict(epoch=(s['epoch']+1)%2**32,salt=salt,stamp=stamp,at=self.clock())
        try:
            self.pending_lease=save_guard(self.profiles.new,dict(self.pending_lease,next_port=t))
        except (OSError,ValueError):
            self.guard_error=True
            raise

    def next_port_allowed(self,s,t):
        from priv import drained,generation
        return bool(self.boot and self.boot!='000000000000' and self.pending_lease['boot']==self.boot
                and 0<=self.clock()-t['at']<=60 and s.get('epoch')==t['epoch'] and s.get('net')
                and s['net'][2]=='wpa' and self.prefs['enabled'] and self.prefs['auto']
                and not self.profiles.manual() and not self.policy_busy() and not self.pending
                and drained(s,s['net'],generation(s))
                and self.owner_stamp(dict(net=s['net']),t['salt'])==t['stamp'])

    def resume_vacant(self,g,s,t):
        from priv import client_key
        self.sleep(g,.15)
        a=self.sample(g)
        if (not self.next_port_allowed(a,t) or client_key(s)!=client_key(a)
                or (self.pending_lease or {}).get('next_port')!=t):
            if (self.pending_lease or {}).get('next_port')==t:
                self.record(g,s,move=dict(spent=True))
            return self.waiting(g,s)
        ticket=self.move_ticket(a)
        if not ticket:
            return self.waiting(g,a)
        self.auto_revision=self.revision
        self.restore_sample=(a,ticket)
        try:
            r=self.restart(g,a,vacant=True)
        finally:
            self.restore_sample=None
        after=self.sample(g)
        self.log('handover',op=g,state=after,rc=r['rc'],phase='vacant_start')
        self.period=.5
        return self.publish(g,'status',after)

    def finish_source(self,g,s,chosen,destination,transfer=None,route_repair=False,boot_repair=False,entry=None):
        """End this START, without an entitlement to restore or rejoin."""
        from storage import save_guard,same_run
        from priv import generation,client_key,controllable,drained,probe_key
        proof=self.pending_lease or {}
        c=proof.get('client')
        net=s['net']
        gen=generation(s)
        def permitted():
            try:
                return bool(c and not c['lost'] and not c.get('reboot')
                    and self.boot and self.boot!='000000000000' and same_run(proof,s,self.boot)
                    and self.valid(g) and not self.policy_busy()
                    and (entry is None or boot_repair and destination==net and transfer is None)
                    and self.choice_active(s,entry)
                    and self.prefs['enabled'] and self.auto_revision==self.revision
                    and not self.pending and chosen()
                    and (self.exit_allowed(s,c,destination) or
                         boot_repair and not c.get('origin') and self.direct_bound(s,c,entry))
                    and (transfer is None or self.original_client(s,c)))
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                return False
        from priv import boot_waiting
        client_ok=boot_waiting(s) if boot_repair else controllable(s,allow_open=bool(c and c.get('exit')))
        if not (permitted() and client_ok):
            return None
        # Spend durably before invoking the helper, including when a
        # reply can be lost. There is deliberately no restore ticket.
        try:
            self.pending_lease=save_guard(self.profiles.new,dict(proof,client=dict(c,lost=True)))
        except (OSError,ValueError):
            self.guard_error=True
            raise
        self.retiring=permitted
        try:
            if not permitted():
                return None
            self.log('before_dhcp',op=g,state=s,phase='client_stop')
            r=self.op(g,'drain',net=net,generation=gen,client_proof=client_key(s),
                      client_stamp=c['stamp'],exit_to=destination if c.get('exit') else None,
                      **(dict(route_repair=True) if route_repair else {}),
                      **(dict(boot_repair=True) if boot_repair else {}),
                      **(dict(transfer=destination,automatic=transfer) if transfer is not None else {}))
        finally:
            self.retiring=None
        a=self.sample(g)
        if (r['rc'] or not r.get('proof') or not drained(a,net,gen)
                or probe_key(a)!=r['proof'] or not permitted()):
            return None
        return r.get('transfer_token') if transfer is not None else r['proof']

    def detach_client(self,g,s,chosen,destination=None):
        """Retire a witnessed old DHCP client before opening a different port."""
        from priv import generation,client_key,detached,radio_only
        from storage import save_guard
        proof=self.pending_lease or {}
        c=proof.get('client')
        old=self.source_network(proof) if c else None
        gen=generation(s)
        def refuse(a,why='client_unknown'):
            self.log('handover',op=g,state=a,phase=why)
            self.publish(g,why,a)
        def allowed(a):
            try:
                return bool(c and old and not c['lost']
                    and self.boot and self.boot!='000000000000' and proof.get('boot')==self.boot
                    and gen==proof.get('run') and gen==generation(a) and not self.profiles.manual()
                    and self.prefs['enabled'] and self.revision==self.auto_revision and self.valid(g)
                    and not self.pending and not self.policy_busy() and chosen()
                    and self.exit_allowed(dict(a,net=old),c,destination))
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                return False
        if not allowed(s):
            return refuse(s)
        for _ in range(3):
            self.sleep(g,.15)
            b=self.sample(g)
            if (not allowed(b) or (self.pending_lease or {}).get('client',{}).get('lost',True)):
                return refuse(b)
            if detached(b,gen) and client_key(b)==client_key(s):
                break
            s=b
        else:
            return refuse(s,'client_busy')
        # Consume BEFORE dispatch. A crash or lost response can never
        # replay DROP. A later free port still permits a fresh selection.
        current=self.pending_lease
        try:
            self.pending_lease=save_guard(self.profiles.new,dict(current,client=dict(current['client'],lost=True)))
        except (OSError,ValueError):
            self.guard_error=True
            raise
        self.retiring=lambda:allowed(b)
        try:
            self.log('before_dhcp',op=g,state=b,phase='detached_stop')
            r=self.op(g,'drain',net=old,generation=gen,detached=True,
                      client_proof=client_key(b),client_stamp=c['stamp'],exit_to=destination,
                      **({'departure':proof['departure']} if proof.get('departure') else {}))
        finally:
            self.retiring=None
        last=None
        for _ in range(6):
            a=self.sample(g)
            if not allowed(a) or not safe(a) or a.get('net') or r.get('stage')=='guard':
                return refuse(a)
            limited=bool(destination and self.manual_entry==destination and r.get('radio_token') and radio_only(a,gen))
            if detached(a,gen,True) or limited:
                key=client_key(a)
                if (key,limited)==last:
                    phase='radio_only' if limited else 'detached_empty'
                    self.log('handover',op=g,state=a,phase=phase,rc=r['rc'])
                    return dict(detached_run=gen,detached_key=key,
                                **({'radio_token':r['radio_token']} if limited else {}))
                last=(key,limited)
            else:
                last=None
            self.sleep(g,.2)
        return refuse(a,'client_busy')

    def retire(self,g,source,chosen):
        """One new manual command. At most one DROP of a witnessed client."""
        from priv import controllable,client_key,generation,drained,probe_key
        from storage import same_run
        proof=self.pending_lease or {}
        c=proof.get('client')
        ticket=self.move_ticket(source)
        def refuse(state,phase='client_unknown'):
            self.guard(g)
            self.log('handover',op=g,state=state,phase=phase)
            self.publish(g,phase,state)
        def valid(a):
            current=self.pending_lease or {}
            return (ticket and c and c['origin'] and not c['lost'] and proof.get('issued')
                    and not current.get('client',{}).get('lost') and self.boot!='000000000000'
                    and same_run(proof,a,self.boot) and self.source_authorized(a,ticket)
                    and self.owner_stamp(a,c['salt'])==c['origin'] and chosen())
        if not valid(source):
            return refuse(source)
        a=source
        for attempt in range(2):
            self.sleep(g,.15)
            b=self.sample(g)
            if not valid(b):
                return refuse(b)
            if not controllable(b) or client_key(b)!=client_key(a):
                # A BOUND or a changed route can arrive during the check.
                # Take a fresh pair, never reuse the SELECTING snapshot.
                a=b
                continue
            def accepted(reply):
                if reply.get('proof'):
                    self.store_lease(b,move=ticket)
            self.retiring=lambda:valid(b)
            try:
                self.log('before_dhcp',op=g,state=b,phase='client_stop')
                r=self.op(g,'drain',net=b['net'],generation=generation(b),
                          client_proof=client_key(b),client_stamp=c['stamp'],_receipt=accepted)
            finally:
                self.retiring=None
            after=self.sample(g)
            if r.get('settling') and r.get('stage')=='drain':
                for _ in range(3):
                    if (not self.source_authorized(after,ticket)
                            or not drained(dict(after,tentative=False),b['net'],generation(b))):
                        break
                    self.sleep(g,.15)
                    cur=self.sample(g)
                    if (drained(after,b['net'],generation(b)) and drained(cur,b['net'],generation(b))
                            and after['config']==cur['config'] and probe_key(after)==probe_key(cur)
                            and self.source_authorized(cur,ticket)):
                        self.record(g,b,move=ticket)
                        r=dict(rc=0,stage='drain',proof=probe_key(cur))
                        after=cur
                        break
                    after=cur
            if r.get('stage')=='guard' and r['rc']==17 and not attempt:
                if valid(after) and client_key(b)!=client_key(after):
                    a=after
                    continue
            if (r['rc'] or not r.get('proof') or not drained(after,b['net'],generation(b))
                    or probe_key(after)!=r.get('proof')):
                if (r.get('stage') in ('drain','drop') or r['rc'] in (124,125)) and (
                        drained(after,b['net'],generation(b)) and self.source_authorized(after,ticket)):
                    self.record(g,b,move=ticket)
                    self.restore_source(g,after)
                    return None
                return refuse(after,'client_busy' if r.get('stage')!='guard' else 'client_unknown')
            if not self.source_authorized(after,ticket) or not chosen():
                self.restore_source(g,after)
                return None
            self.log('handover',op=g,state=after,phase='client_stopped')
            return after,ticket
        return refuse(a,'client_busy')

    def source_result(self,g,s,phase):
        self.guard(g)
        self.log('handover',op=g,state=s,phase=phase)
        # A failed target never receives a successful join notification.
        if phase=='source_failed' and safe(s) and s.get('net') and s.get('unconfirmed'):
            # Never delegate this refusal to the generic auto-repair path.
            # In particular a different RUN was not acquired by this join.
            if not (self.pending_lease or {}).get('move'):
                self.record(g,s,move=dict(spent=True))
            self.blocked=True
            self.join_pause='failed'
        if phase=='source_restored':
            self.clear_join_pause()
            self.blocked=False
        self.period=.5
        return self.publish(g,phase,s)

    def restore_source(self,g,s):
        """Consume this operation's DROP once. Never re-associate or renew."""
        from priv import drained,generation,probe_key
        from storage import same_run
        proof=self.pending_lease or {}
        move=proof.get('move')
        def allowed(a):
            return (move and not move.get('spent') and same_run(proof,a,self.boot)
                    and drained(a,a['net'],proof['run']) and self.source_authorized(a,move))
        if not allowed(s):
            return self.source_result(g,s,'source_failed')
        # A transient snapshot cannot authorize a DHCP start.
        self.sleep(g,.2)
        again=self.sample(g)
        if (not allowed(again) or probe_key(s)!=probe_key(again)
                or self.pending_lease is not proof):
            return self.source_result(g,again,'source_failed')
        spent=dict(move,spent=True)
        self.record(g,again,move=spent)
        if not self.source_authorized(again,spent):
            return self.source_result(g,again,'source_failed')
        self.watch.reset(None)
        self.log('before_dhcp',op=g,state=again,phase='source_start')
        for attempt in range(2):
            self.restore_sample=(again,spent)
            try:
                r=self.start_empty(g,again,spent)
            finally:
                self.restore_sample=None
            # Only rc=17/guard proves the initial precondition failed before
            # cache or START. An absent, late or ambiguous reply never retries.
            if attempt or r['rc']!=17 or r.get('stage')!='guard':
                break
            next_sample=self.sample(g)
            if (not drained(next_sample,again['net'],generation(again))
                    or not self.source_authorized(next_sample,spent)
                    or next_sample['config']!=again['config']
                    or probe_key(next_sample)==probe_key(again)):
                break
            self.log('handover',op=g,state=next_sample,phase='recheck')
            again=next_sample
        if r['rc']:
            self.log('dhcp_error',op=g,rc=r['rc'],state=again,stage=r.get('stage'))
            return self.source_result(g,self.sample(g),'source_failed')
        deadline=self.clock()+24
        while True:
            now=self.sample(g)
            if (not self.source_authorized(now,spent) or not safe(now)
                    or not now.get('port_valid') or now.get('leaving')):
                return self.source_result(g,now,'source_failed')
            if ready(now) and now.get('ack_id') and now.get('lease')=='BOUND':
                return self.source_result(g,now,'source_restored')
            if self.clock()>=deadline:
                return self.source_result(g,now,'source_failed')
            self.sleep(g,.3)

    def replace_route_lease(self,g,s,proof,permitted):
        """One extension, then at most one witnessed same-port replacement."""
        from priv import client_key
        c=proof['client']
        ext=self.route_extension
        if not (ext and ext['stamp']==c['stamp'] and ext['revision']==self.revision
                and ext['old'] and ext['old']!=c.get('transaction')
                and 8<=self.clock()-ext['time']<=30 and self.original_client(s,c)):
            return False
        a=self.sample(g)
        ticket=self.move_ticket(a)
        if (not ticket or self.pending_lease is not proof or not permitted(a)
                or client_key(s)!=client_key(a) or self.route_extension is not ext):
            return False
        # The durable budget was consumed BEFORE issuing EXTEND. Consume
        # its volatile continuation before any DROP, even on cancellation.
        self.route_extension=None
        self.auto_revision=ext['revision']
        def authorized():
            return permitted(a) and self.source_authorized(a,ticket)
        self.log('repair',state=a,op=g,phase='route_replace')
        r=self.replace_client(g,a,ticket,authorized,route_repair=True)
        if r is None:
            self.publish(g,'client_unknown',self.sample(g))
            return True
        after=self.sample(g)
        self.log('repair',op=g,state=after,rc=r['rc'],phase='refused' if r['rc'] else 'issued')
        self.period=.5
        self.publish(g,'status',after)
        return True

    def repair_boot(self,g,s,*,deadline=None):
        """One first-RUN fallback. Consume continuity before DROP. No radio cycle."""
        from priv import boot_waiting,boot_route_transition,client_key
        proof=self.pending_lease or {}
        c=proof.get('client') or {}
        entry=getattr(self,'direct_scope',None)
        ticket=self.move_ticket(s,entry=entry)
        def bound():
            return (self.original_client(s,c) or
                    not c.get('origin') and self.direct_bound(s,c,entry))
        if (not proof.get('boot_bound') or proof.get('confirmed') or not ticket
                or not boot_waiting(s) or not bound()):
            return
        def permitted():
            return (self.source_authorized(s,ticket) and bound()
                    and (not self.start_target or self.start_target()))
        # Own all rereads in this request, including an explicit choice
        # during manual pause. A later automatic poll cannot inherit it.
        def eligible(state):
            return (self.valid(g) and (deadline is None or self.clock()<deadline)
                    and permitted() and self.pending_lease is proof and boot_waiting(state)
                    and not read_gap(state) and not state.get('partial_read')
                    and (not state.get('route') or
                         state.get('ack_match') and state.get('onlink')))
        if not eligible(s):
            return
        first=previous=client_key(s)
        alternate=None
        for attempt in range(3):
            self.sleep(g,.25)
            a=self.sample(g)
            if not eligible(a):
                return
            current=client_key(a)
            if current==previous:
                break
            if attempt==0 and boot_route_transition(s,a):
                alternate=current
                self.log('handover',op=g,state=a,phase='route_settle')
            elif alternate is None or current not in (first,alternate):
                return
            previous=current
        else:
            return  # Oscillation. No pair agreed. No operation was issued.
        if a.get('ack_id'):
            # Reject the cached transaction even after a fresh START.
            self.departure=(a['net'],[c['salt'],c['transaction']])
        self.log('repair',op=g,state=a,phase='boot_retry')
        self.replace_client(g,a,ticket,permitted,boot_repair=True,entry=entry)

    def replace_client(self,g,a,ticket,permitted,**reason):
        # The controller owns the only same-port DROP -> empty proof -> START
        # transition, both for a silent boot client and a missing route.
        from priv import drained,generation,probe_key
        closed=self.finish_source(g,a,permitted,a['net'],**reason)
        b=self.sample(g)
        if (not closed or not drained(b,a['net'],generation(a)) or probe_key(b)!=closed
                or not permitted() or not self.source_authorized(b,ticket)):
            return None
        self.restore_sample=(b,ticket)
        try:
            return self.restart(g,b,vacant=True)
        finally:
            self.restore_sample=None

    def local_path(self,g,s):
        """Bounded repair per RUN even across restarts. No WLAN or DNS mutation."""
        import json
        from priv import missing_route,drained,client_key,generation
        from storage import same_run
        proof=self.pending_lease or {}
        c=proof.get('client',{})
        gen=generation(s)
        rev=self.revision
        empty=bool(c.get('vacated'))
        def permitted(a):
            if (not c.get('origin') or c.get('reboot') or not self.boot or self.boot=='000000000000'
                    or not self.valid(g) or self.closed or self.pending or self.policy_busy()
                    or self.profiles.manual() or self.revision!=rev or not self.prefs['enabled']
                    or not same_run(proof,a,self.boot) or not safe(a) or a.get('published')
                    or a.get('other_default') or (a.get('survey') or {}).get('phase') in (1,4)):
                return False
            if empty:
                if not drained(a,a['net'],gen):
                    return False
            elif c.get('lost') or not missing_route(a):
                return False
            return self.owner_stamp(a,c['salt'])==c['origin']
        if not permitted(s):
            self.route_issue=None
            return False
        key=(client_key(s),rev,empty)
        now=self.clock()
        if not self.route_issue or self.route_issue[0]!=key:
            self.route_issue=(key,now)
            self.log('repair',state=s,op=g,phase='route_wait')
            return False
        if now-self.route_issue[1]<4:
            return False
        stamp=self.profiles.new/'local-attempt'
        try:
            try:
                prev=json.loads(read(stamp))
            except FileNotFoundError:
                prev=None
            if prev is not None and prev['boot']==self.boot and prev['run']==gen:
                return False if empty else self.replace_route_lease(g,s,proof,permitted)
            a=self.sample(g)
            if (self.pending_lease is not proof or client_key(a)!=key[0] or not permitted(a)):
                self.route_issue=None
                return False
            write(stamp,json.dumps(dict(boot=self.boot,run=gen)))
            sync_folder(self.profiles.new)
        except (OSError,ValueError,TypeError,KeyError):
            self.log('repair',state=s,op=g,phase='refused')
            return False
        if not permitted(a):
            return False
        self.auto_revision=rev
        self.log('before_dhcp',state=a,op=g,phase='vacant_start' if empty else 'route_refresh')
        if empty:
            self.restore_sample=(a,self.move_ticket(a))
            try:
                if not self.restore_sample[1]:
                    return False
                r=self.restart(g,a,vacant=True)
            finally:
                self.restore_sample=None
        else:
            self.retiring=lambda:permitted(a)
            try:
                def accepted(_):
                    if self.valid(g) and permitted(a):
                        self.route_extension=dict(time=self.clock(),revision=rev,stamp=c['stamp'],
                                                  old=c.get('transaction'))
                    if not proof.get('confirmed'):
                        from storage import save_guard
                        try:
                            self.pending_lease=save_guard(self.profiles.new,dict(proof,refresh=True))
                        except (OSError,ValueError):
                            self.guard_error=True
                            raise
                r=self.extend_address(g,a,accepted,client_proof=key[0],client_stamp=c['stamp'])
            finally:
                self.retiring=None
        after=self.sample(g)
        self.log('repair',op=g,state=after,rc=r['rc'],phase='refused' if r['rc'] else 'issued')
        self.period=.5
        self.publish(g,'status',after)
        return True

    def repair_allowed(self,s,rev):
        if (not ready(s) or s['net'][2]!='wpa' or not s.get('ack_id')
                or s.get('gateways')!=[s['gateway']] or s.get('lease')!='BOUND'
                or not s.get('port_valid') or not s.get('started_ns')
                or not self.prefs['enabled'] or not self.prefs['external']
                or self.profiles.manual() or self.policy_busy() or self.blocked
                or self.joining or self.late or self.revision!=rev or self.pending
                or s.get('published') or (s.get('survey') or {}).get('phase') in (1,4)):
            return False
        return self.permitted_owner(s) is not None

    def repair_path(self,g,s):
        # Independent from DHCP readiness and from discretionary roaming.
        # Only a repeated local neighbour failure can spend this budget.
        w=self.watch
        now=self.clock()
        key=identity(s)
        if (w.key!=key or not self.prefs['external'] or self.path_suspect and
                (self.path_suspect[:2]!=(key,self.revision) or now-self.path_suspect[2]>45)):
            self.path_suspect=None
        if w.busy or w.last is None or w.key!=key or self.path_seen==(key,w.last):
            return False
        self.path_seen=(key,w.last)
        if self.path_verify is not None:
            phase=('stale' if self.path_verify!=key else
                   'repaired' if w.status=='internet' else 'unverified')
            self.log('repair',state=s,op=g,phase=phase,probe=w.status)
            self.path_verify=None
        d=w.details
        if (w.status!='gateway_down' or d.get('neighbour')!='incomplete'
                or d.get('gw_path')!='iwx' or d.get('web_ok')!=0
                or d.get('count')!=2 or not 0<=now-w.last<=8 or
                not self.repair_allowed(s,self.revision)):
            self.path_suspect=None
            return False
        run=(s['epoch'],s['started_ns'])
        if self.path_spent==run or now<self.path_due:
            return False
        # No sequence of polls can turn one observation into two.
        if (not self.path_suspect or self.path_suspect[:2]!=(key,self.revision)
                or not 3<=w.last-self.path_suspect[2]<=45):
            self.path_suspect=(key,self.revision,w.last)
            w.due=now+3
            self.log('repair',state=s,op=g,phase='recheck',reason='gateway')
            return True
        _,rev,_=self.path_suspect
        self.path_suspect=None
        after=self.sample(g)
        self.guard(g)
        if key!=identity(after) or not self.repair_allowed(after,rev):
            self.log('repair',state=after,op=g,phase='stale')
            return True
        # Reserve one attempt before IPC. A restart of Tray or a lost
        # reply must not grant an immediate second attempt for this RUN.
        import json
        stamp=self.profiles.new/'path-attempt'
        try:
            try:
                prev=json.loads(read(stamp))
            except FileNotFoundError:
                prev=None
            if prev and prev['boot']==self.boot and (
                    prev['run']==list(run) or now-prev['time']<120):
                self.path_spent=run
                self.log('repair',state=after,op=g,phase='exhausted')
                return False
            write(stamp,json.dumps(dict(boot=self.boot,run=run,time=now)))
        except (OSError,ValueError,TypeError,KeyError):
            self.path_spent=run
            self.log('repair',state=after,op=g,phase='refused')
            return False
        self.guard(g)
        if not self.repair_allowed(after,rev):
            return False
        from priv import probe_key
        self.path_spent=run
        self.path_due=now+120
        self.path_revision=rev
        self.log('repair',state=after,op=g,phase='arp',reason='gateway',attempt=1)
        self.repair_sample=after
        try:
            r=self.op(g,'repair',net=after['net'],generation=list(run),proof=probe_key(after))
        finally:
            self.repair_sample=None
        self.log('repair',state=after,op=g,phase='refused' if r['rc'] else 'issued',
                 rc=r['rc'],stage=r.get('stage','arp'),errno=r.get('errno'))
        self.path_verify=key
        w.reset(None)
        self.scan_due=max(self.scan_due,self.clock()+6)
        self.period=.3
        return True

    def healthy(self,s):
        self.clear_join_pause()
        self.losses=0
        # A fleeting ready sample must not refill the per-RUN budget.
        if 'epoch' not in s:
            self.repairs=0
        self.last_good=s['net']
        self.next_try=0
        self.unusable_since=None
        self.penalties.pop(tuple(s['net']),None)
        if self.failed_assoc.pop(tuple(s['net']),None) is not None:
            try:
                if read(self.last_assoc).split()[:1]==[profile_id(s['net'])]:
                    self.last_assoc.unlink()
            except (OSError,ValueError):
                pass

    def sample(self,g):
        s=super().sample(g)
        self.recall_port(s)
        for name in ('binding','start_binding'):
            grant=getattr(self,name)
            if grant and (self.radio_key(s)!=grant[0] or not safe(s)
                    or not s.get('port_valid') or s.get('leaving') or self.clock()>=grant[3]
                    or (s.get('survey') or {}).get('disabled')):
                setattr(self,name,None)
        if 'epoch' in s and safe(s):
            pair=(s['epoch'],s.get('started_ns'))
            if pair!=self.repair_run:
                self.repair_run=pair
                self.repairs=0
                self.repair_due=0
                self.unusable_since=None
            if self.faults is not None and s.get('fw_faults')!=self.faults:
                self.stale=True
                self.scan_due=self.next_try=0
                self.fallback=None
                self.watch.reset(None)
                self.log('recovered',op=g,state=s,phase='fw_fault')
            self.faults=s.get('fw_faults')
            if not self.prefs['enabled'] or (s.get('survey') or {}).get('disabled'):
                self.last_radio=None
            elif s['net']:
                self.last_radio=s['net']
            elif self.last_radio and self.prefs['enabled'] and not self.profiles.manual():
                lost=self.last_radio
                self.last_radio=self.last_good=None
                self.clear_late()
                # A failed DHCP on a once-authorized port must not pin
                # recovery after radio loss, including during a survey.
                self.clear_join_pause()
                self.losses=0
                self.scan_due=self.next_try=0
                self.aps=[a for a in self.aps if a['net']!=lost]
                self.stale=True
                self.empty_rounds=0
                self.penalties[tuple(lost)]=(0,self.clock()+4)
                self.log('lost',op=g,state=s,subject=lost,phase='radio')
                s=dict(s,radio_lost=True)
        return s

    def op(self,g,name,**data):
        if name in ('wpa','open') and data.get('auto'):
            if self.revision!=self.auto_revision:
                raise Cancelled()
            if self.policy_busy() or not self.prefs['auto'] or (
                    name=='open' and not self.permit_open(data['net'])):
                raise Cancelled()
        if name in ('wpa','open'):
            # Retire the source before the intentional link-down. Reacquire
            # from a live port sample, even if the operation is cancelled.
            self.last_radio=self.last_good=None
            self.losses=0
        if name in ('wpa','open','leave','radio_off','radio_on'):
            self.open_request=self.portal_run=None
            if name in ('leave','radio_off','radio_on'):
                self.binding=self.start_binding=None
        result=super().op(g,name,**data)
        trace=self.command_trace
        if trace is not None:
            if name=='status':
                trace['state']=result.get('state',{})
            else:
                sent=result.get('stage') not in ('guard','pfexec')
                trace['sent'] |= sent
                self.log('command',op=g,action=name,phase='issued' if sent else 'refused',
                         stage=result.get('stage','helper'),rc=result['rc'])
        if name=='open' and data.get('auto') is False and not result['rc']:
            self.open_request=(g,data['net'])
        if name=='status' and result.get('state'):
            s=result['state']
            if s.get('abi') is not True or ('survey' in s and not s['survey']):
                result=dict(result,state=dict(s,present=False,abi=False))
        return result

    def fail(self,g,key,s,auto):
        if key=='lost' and 'epoch' in s and safe(s) and not s['net'] and not self.profiles.manual():
            self.clear_join_pause()
            self.blocked=False
            self.scan_due=self.next_try=0
            self.log('failure',op=g,state=s,phase=key)
            return self.publish(g,'lost',s)
        if not auto and not self.profiles.manual():
            self.guard(g)
            # Controller.fail blocks interactive failures. Give that block
            # an explicit lifetime and reason. Never retain/replay user input.
            retry=(self.saved_attempt and self.prefs['auto'] and
                   key in ('auth_timeout','join_failed','lost','dhcp_timeout'))
            self.join_pause='retry' if retry else 'failed'
            delay=(60 if key=='dhcp_timeout' else 12) if retry else 0
            self.next_try=self.clock()+delay
            self.log('pause',manual=False,op=g,phase=key,delay=delay)
        if auto:
            n=self.recent
            if n:
                k=tuple(n)
                count=min(5,self.penalties.get(k,(0,0))[0]+1)
                delay=((4,12,120,300,900) if 'mlme' in s and key in ('auth_timeout','join_failed') else (12,40,300,600,900))[count-1]
                if (key=='join_failed' and s.get('parked') and s.get('mlme')==1
                        and not s.get('published') and s.get('assoc_exhausted')):
                    self.failed_assoc[k]=self.clock()+300
                    if n[2]=='wpa':
                        try:
                            write(self.last_assoc,profile_id(n)+' '+str(int(time.time())))
                        except (OSError,ValueError):
                            self.log('save_failed',op=g)
                self.penalties[k]=(count,self.clock()+delay)
                self.next_try=self.clock()+4
                self.scan_due=self.next_try
                self.log('cooldown',op=g,subject=n,delay=delay,attempt=count,phase=key)
                self.retry=count-1
                # A target exhausted in ASSOC does not invalidate *another*
                # observed WPA AP. Give that AP one chance on the next poll.
                if (count==1 and key=='join_failed' and self.source=='foreground'
                        and not self.switch_from and self.fast_choices(s,n)):
                    self.fallback=(tuple(n),s['epoch'],s.get('fw_faults'),self.scan_time)
                    self.next_try=self.scan_due=self.clock()
                    self.period=0.15
        return super().fail(g,key,s,auto)

    def waiting(self,g,s):
        # No WPA / renew / switch during DHCP grace. A live, enabled
        # association still permits an independently paced UMAC survey.
        if (s.get('net') and s.get('survey') and s.get('checking_radio')!=1 and self.prefs['refresh']
                and self.clock()>=self.scan_due):
            self.scan_reason='visible' if self.visible else 'quiet'
            self.discover(g,s)

    def log_policy(self,g):
        manual=self.profiles.manual()
        pending=self.policy_busy()
        delay=max(0,int(1000*(self.next_try-self.clock())))
        phase=('disabled' if not self.prefs['enabled'] else 'pending' if pending else
               'manual' if manual else 'auto_off' if not self.prefs['auto'] else
               'blocked' if self.blocked or self.join_pause else 'cooldown' if delay else 'allowed')
        self.log('policy',op=g,phase=phase,manual=manual,enabled=self.prefs['enabled'],
                 auto=self.prefs['auto'],switch=self.prefs['switch'],pending=pending,
                 blocked=bool(self.blocked or self.join_pause),delay=delay,policy_rev=self.revision,
                 committed=self.ack)

    def discover(self,g,s):
        self.log_policy(g)
        if (not (safe(s) or s.get('net') and radio_allowed(s)) or not self.prefs['enabled'] or self.guard_error
                or s.get('fw_hold') or s.get('leaving') or s.get('checking_radio')==1
                or s.get('net') and (s.get('fw_dead') or s.get('port_valid') is False)
                or (s.get('survey') or {}).get('disabled')):
            return s,False
        start=self.clock()
        self.scanning=True
        self.log('scan_begin',op=g,state=s,phase=self.scan_reason)
        try:
            self.publish(g,'searching',s)
            req={}
            if s.get('net') and 'epoch' in s:
                req['survey_run']=[s['epoch'],s.get('started_ns')]
            r=self.op(g,'scan',**req)
            after=self.sample(g)
        finally:
            self.scanning=False
        elapsed=self.clock()-start
        if not self.aps or r['rc']==0:
            self.cached=bool(s.get('net') and r.get('source')!='umac')
        self.source=r.get('source','cached' if self.cached else 'foreground')
        if s.get('survey') and s.get('net') and self.source!='umac':
            r=dict(r,rc=r['rc'] or 95)
        success=(r['rc']==0 and isinstance(r.get('aps'),list) and elapsed<=36
                 and (safe(after) or after.get('net') and radio_allowed(after)) and not (after.get('survey') or {}).get('disabled')
                 and not (after.get('fw_hold') or after.get('checking_radio')==1 or after.get('leaving'))
                 and not (after['net'] and (after.get('fw_dead') or after.get('port_valid') is False))
                 and self.radio_key(after)==self.radio_key(s)
                 and s['net']==after['net'] and
                 all(s.get(k)==after.get(k) for k in ('epoch','started_ns')))
        if success and not s.get('net') and 'parked' in after:
            # Even a successful dladm query may have read the live node
            # tree during a directed search, not an idle full pass.
            success=(self.source=='foreground' and after['parked'] and
                     not after.get('published') and after.get('mlme')==1)
        if success:
            self.partial=bool(r.get('full') or len(r['aps'])>256)
            self.aps=r['aps'][:256]
            self.scan_time=self.clock()-r.get('age_ms',0)/1000
        self.stale=not success
        self.scan_due=self.clock()+(8 if self.visible else 24)
        if s.get('survey'):
            # Adaptive spacing measured from completion, no queued refresh debt.
            if s.get('net'):
                self.scan_due=self.clock()+(min(60,max(16,elapsed*4)) if self.visible else 300)
            else:
                self.scan_due=self.clock()+(8 if self.visible else 12)
            if not success:
                self.scan_due=self.clock()+(30 if self.visible else 90)
        # A transient busy/down transition while disconnected should
        # not inherit the 90 s quiet-mode survey penalty. A failed
        # discovery still grants no permission to use an old tree.
        if (not success and not s.get('net') and not after.get('net')
                and 'parked' in after and safe(after)
                and not (after.get('survey') or {}).get('disabled')
                and self.prefs['auto'] and not self.profiles.manual()):
            self.empty_rounds=min(4,self.empty_rounds+1)
            self.scan_due=self.clock()+(3,6,12,24)[self.empty_rounds-1]
        if after.get('radio_lost'):
            self.scan_due=0
        if success and not after.get('net') and (self.blocked or self.join_pause
                or self.profiles.manual() or not self.prefs['auto'] or self.policy_busy()):
            # A survey can succeed while automatic selection is inhibited.
            # Report eligibility without reading any credential into a log.
            saved,opts=self.options()
            for ap in self.aps[:32]:
                net=ap['net']
                if saved.get(net[1])==net:
                    allowed,priority=opts[net[1]]
                    self.log('candidate',op=g,subject=net,phase='paused',allowed=allowed,
                             priority=priority,policy_rev=self.revision)
        self.log('scan_end',op=g,state=after,source=self.source,seq=r.get('seq'),full=r.get('full'),age_ms=r.get('age_ms'),count=len(self.aps),rc=r['rc'],ms=int(elapsed*1000),
                 fresh=success and not self.cached,cached=self.cached)
        self.publish(g,'scanned' if success else 'scan_failed',after)
        self.finish_late(g,after)
        return after,success

    def alternative(self,g,s):
        now=self.clock()
        if (not self.watch.prolonged() or self.switch_used or now<self.switch_due or
                not self.prefs['switch'] or not self.prefs['auto'] or not self.prefs['external']
                or self.profiles.manual() or self.join_pause or self.blocked or self.joining or self.late):
            return False
        self.switch_due=now+SWITCH_WINDOW
        self.scan_reason='recovery'
        after,ok=self.discover(g,s)
        if (not ok or self.source!='umac' or identity(after)!=identity(s) or not ready(after)
                or not self.watch.prolonged()):
            return True
        saved,opts=self.options()
        choices=candidates(self.aps,saved,opts,self.profiles.last(),self.penalties,now,self.open_grants())
        choices=[n for n in choices if n[::2]!=s['net'][::2] and self.fresh(n)]
        if not choices:
            self.log('switch',op=g,state=s,phase='preserved')
            return True
        # Revalidate against a live sample, not the pre-survey association.
        cur=self.sample(g)
        if not ready(cur) or identity(cur)!=identity(s) or self.profiles.manual():
            return True
        self.guard(g)
        write(self.ticket_file,str(int(time.time())))
        self.switch_due=self.clock()+SWITCH_COOLDOWN
        self.switch_used=True
        self.switch_from=s['net']
        self.recent=choices[0]
        self.verifying=self.recent
        # Block additional discretionary switching, not ordinary recovery
        # to a usable source AP after a failed handover.
        self.log('switch',op=g,subject=self.recent,phase=self.watch.status,delay=SWITCH_COOLDOWN)
        try:
            self.connect(g,cur,self.recent,auto=True)
        finally:
            self.switch_from=self.recent=None
        return True

    def fast_choices(self,s,failed):
        if (not safe(s) or s.get('net') or 'epoch' not in s or s.get('mlme')!=1
                or s.get('parked') is not True or s.get('published')!=0
                or s.get('leaving') or s.get('fw_dead') or s.get('fw_hold')
                or self.stale or self.partial or self.cached or self.scan_time is None
                or not 0<=self.clock()-self.scan_time<=22 or self.profiles.manual()
                or not self.prefs['auto'] or not self.prefs['enabled']):
            return []
        saved,opts=self.options()
        return [n for n in candidates(self.aps,saved,opts,self.profiles.last(),self.penalties,self.clock())
                if n[2]=='wpa' and n[1]!=failed[1] and self.fresh(n)]

    def idle(self,g,s):
        now=self.clock()
        if not safe(s) or self.guard_error:
            if (not self.guard_error and s.get('net') and radio_allowed(s)
                    and self.prefs['refresh'] and now>=self.scan_due):
                self.discover(g,s)
            self.losses=0
            self.unusable_since=None
            return
        if s.get('fw_hold'):
            self.stale=True
            self.scan_due=self.next_try=0
            return
        if s.get('fw_dead') and s.get('net'):
            return
        if (s.get('survey') or {}).get('disabled'):
            # A disabled survey and a live port contradict each other.
            # Wait for a coherent sample before automatic radio control.
            if not s.get('net') and not s.get('port_valid') and now>=self.radio_retry:
                self.radio_retry=now+60
                self.op(g,'radio_on')
            return
        if s.get('net') and s.get('checking_radio'):
            # No lease repair or roam on a watchdog challenge. Avoid
            # extending a probe train with periodic off-channel dwell.
            return self.waiting(g,s)
        if ready(s):
            self.route_issue=None
            self.healthy(s)
            if self.repair_path(g,s):
                return
            if self.alternative(g,s):
                return
            if self.watch.busy or (self.path_suspect and self.path_suspect[0]==identity(s)):
                # Do not let an automatic UMAC survey hide the first probe
                # or lengthen a local fault confirmation.
                return
            self.scan_reason='visible' if self.visible else 'quiet'
            if (self.visible or s.get('survey')) and self.prefs['refresh'] and now>=self.scan_due:
                self.discover(g,s)
            return
        self.scan_reason='recovery'
        move=(self.pending_lease or {}).get('move')
        if move and s.get('net') and s.get('unconfirmed'):
            # A terminated process can leave a signed boot observation
            # before the first ACK. Restart the *wait*, not the client.
            if self.pending_lease.get('boot_bound'):
                from priv import boot_waiting
                c=self.pending_lease.get('client') or {}
                if c.get('origin') and not c['lost'] and boot_waiting(s):
                    if not self.boot_pending or self.boot_pending[0]!=c['stamp']:
                        self.boot_pending=(c['stamp'],now)
                    elif now-self.boot_pending[1]>=12:
                        self.auto_revision=self.revision
                        self.repair_boot(g,s)
                        return self.publish(g,'status',self.sample(g))
                else:
                    self.boot_pending=None
            if self.pending_lease.get('next_port'):
                return self.resume_vacant(g,s,self.pending_lease['next_port'])
            if self.local_path(g,s):
                return
            # Recovery is completion of a verified manual transaction. It
            # never grants the normal reconnect loop an additional attempt.
            from priv import drained,generation
            if (not move.get('spent') and drained(s,s['net'],generation(s))
                    and self.source_authorized(s,move)):
                return self.restore_source(g,s)
            # Spending a DHCP attempt cannot retire the radio observation
            # schedule. This branch is read-only even with auto disabled.
            return self.waiting(g,s)
        if self.last_good:
            if not self.losses:
                self.loss_start=now
            self.losses+=1
            if self.losses<2 or now-self.loss_start<4:
                return
            self.last_good=None
            self.scan_due=0
        if s['net'] and 'epoch' in s and s.get('unconfirmed'):
            if self.unusable_since is None:
                self.unusable_since=now
            # Never initiate a request on an occupied client from a poll.
            # The normal move/route owner above handles a vacated known RUN.
            from priv import drained,generation
            proof=self.pending_lease or {}
            vacant=drained(s,s['net'],generation(s))
            retry=now-self.unusable_since>=90 and not vacant
            # At most two eligibility checks on a stalled observation. The
            # occupied case returns at restart's guard, before IPC. A real
            # START persists a spent move and bypasses this fallback forever.
            if (not self.profiles.manual() and self.prefs['auto'] and not self.blocked
                    and self.repairs<2 and now>=self.repair_due
                    and (retry or vacant and (not proof.get('issued') or
                         proof.get('confirmed') and now-self.unusable_since>=4))):
                self.repairs+=1
                self.repair_due=now+120
                self.auto_revision=self.revision
                r=self.restart(g,s,vacant=True)
                if r['rc']:
                    self.log('dhcp_error',op=g,state=s,rc=r['rc'],stage=r.get('stage'))
                return
            return self.waiting(g,s)
        if s['net']:
            if self.unusable_since is None:
                self.unusable_since=now
            # Give an existing association time to obtain DHCP without
            # changing AP. Never tear down a working foreign connection.
            if now-self.unusable_since<24:
                return
        else:
            self.unusable_since=None
        blocked=self.blocked or self.join_pause or self.profiles.manual() or not self.prefs['auto']
        if s.get('survey') and s.get('net'):
            # Pre-RUN216 injected transcripts have no epoch. They cannot
            # reach the real IPC endpoint or authorize a native mutation.
            if ('epoch' not in s and not blocked and self.repairs<2 and now>=self.repair_due
                    and not s.get('tentative') and not s.get('rcs',{}).get('dhcp')
                    and not (s.get('ip') and s['lease'] in ('BOUND','RENEWING','REBINDING'))):
                self.repair_due=now+120
                self.legacy_address(g,s)
            if self.prefs['refresh'] and now>=self.scan_due:
                self.discover(g,s)
            return
        if now<self.scan_due or now<self.next_try:
            return
        if blocked:
            if self.prefs['refresh']:
                self.discover(g,s)
                if not self.visible:
                    self.scan_due=self.clock()+90
            return
        if self.fallback:
            failed,epoch,faults,stamp=self.fallback
            self.fallback=None
            if (s.get('epoch'),s.get('fw_faults'),self.scan_time)==(epoch,faults,stamp):
                options=self.fast_choices(s,failed)
                if options:
                    self.guard(g)
                    self.recent=options[0]
                    self.log('before_auto',op=g,state=s,phase='alternate',cached=True,
                             age_ms=int((self.clock()-stamp)*1000))
                    try:
                        self.connect(g,s,self.recent,auto=True)
                    finally:
                        self.recent=self.fallback=None
                    return
        s,ok=self.discover(g,s)
        if not ok or ready(s):
            return
        saved,opts=self.options()
        self.penalties={k:v for k,v in self.penalties.items() if v[1]+900>now}
        choices=candidates(self.aps,saved,opts,self.profiles.last(),self.penalties,now,self.open_grants())
        if s['net']:
            choices=[n for n in choices if n==s['net']]
        # With equal configured priority try a recently responsive WPA AP
        # before a peer that exhausted its ASSOC exchange. Never promote open.
        if choices and choices[0][2]=='wpa' and self.failed_assoc.get(tuple(choices[0]),0)>now:
            preferred=next((n for n in choices[1:] if n[2]=='wpa'
                and opts[n[1]][1]==opts[choices[0][1]][1]
                and self.failed_assoc.get(tuple(n),0)<=now),None)
            if preferred:
                choices.remove(preferred)
                choices.insert(0,preferred)
        observed=[ap for ap in self.aps if ap['net'][1] in saved]
        observed.sort(key=lambda ap:not choices or ap['net']!=choices[0])
        for ap in observed[:32]:
            n=ap['net']
            why=('incompatible' if saved[n[1]]!=n else 'disabled' if not opts[n[1]][0]
                 else 'selected' if choices and choices[0]==n else 'available' if n in choices
                 else 'cooldown' if self.penalties.get(tuple(n),(0,0))[1]>now else 'preserved')
            self.log('candidate',op=g,subject=n,phase=why,allowed=opts[n[1]][0],priority=opts[n[1]][1],
                     level=level(ap.get('signal')),source='mode' if ap.get('band') else 'unknown')
        if not choices:
            if 'parked' in s and not self.visible:
                self.empty_rounds=min(4,self.empty_rounds+1)
                self.scan_due=self.clock()+(3,6,12,24)[self.empty_rounds-1]
            until=[p[1] for p in self.penalties.values() if p[1]>self.clock()]
            if until:
                self.scan_due=min(self.scan_due,min(until))
            return
        self.guard(g)
        self.empty_rounds=0
        self.recent=choices[0]
        self.log('before_auto',op=g,state=s)
        try:
            self.connect(g,s,self.recent,auto=True)
        finally:
            self.recent=None

    def power(self,g,enabled):
        self.guard(g)
        self.clear_late()
        self.open_request=self.portal_run=None
        if enabled:
            self.settings.set('enabled',True)
            if held(self.power_marker):
                try:
                    finish(self.power_marker)
                except (OSError,ValueError):
                    self.prefs['enabled']=False
                    raise
        else:
            self.prefs['enabled']=False
            try:
                arm(self.power_marker)
            except (OSError,ValueError):
                self.log('save_failed',op=g)
        self.off_failed=False
        self.clear_join_pause()
        self.log('power',phase='requested',enabled=enabled,op=g)
        self.power_confirmed=False
        self.verifying=None
        self.watch.reset(None)
        self.off_pending=not enabled
        # Keep the age of the last real survey during a pending OFF.
        if enabled:
            self.aps=[]
            self.scan_time=None
            self.source='unknown'
            self.partial=self.cached=False
        self.scan_due=self.next_try=0
        self.stale=True
        self.last_good=self.last_radio=None
        self.unusable_since=self.repair_run=None
        self.empty_rounds=self.losses=self.radio_retry=self.repair_due=0
        self.blocked=False
        self.penalties.clear()
        if not enabled:
            # Do not queue radio OFF behind an unrelated preference fsync.
            # Persist before allowing ON or releasing the instance lock.
            try:
                return self.off(g)
            finally:
                try:
                    self.settings.set('enabled',False)
                    if held(self.power_marker):
                        finish(self.power_marker)
                except (ValueError,OSError):
                    self.unsafe=True
                    self.log('save_failed',op=g)
                    self.on_policy()
        s=self.sample(g)
        self.log('power',phase='preflight',op=g,state=s,enabled=True)
        if not radio_allowed(s):
            return self.publish(g,'unavailable',s)
        if (s.get('survey') or {}).get('disabled'):
            if self.op(g,'radio_on')['rc']:
                return self.publish(g,'unavailable',s)
            s=self.sample(g)
            if not radio_allowed(s) or (s.get('survey') or {}).get('disabled',True):
                return self.publish(g,'unavailable',s)
        self.log('power',phase='confirmed',op=g,enabled=True,state=s)
        self.publish(g,'status',s)
        if ready(s) or self.profiles.manual() or not self.prefs['auto']:
            return self.discover(g,s)
        if s.get('resume_key') and s.get('net'):
            # Cancelled OFF after an acknowledged DROP and a refused
            # radio command. Never start on the old association or roam.
            # Only a new, visible and enabled WPA selection can re-enter.
            after,ok=self.discover(g,s)
            net=s['net']
            if (ok and not self.partial and not self.cached and after.get('resume_key')
                    and after.get('net')==net and net[2]=='wpa' and self.fresh(net)
                    and not self.policy_busy() and self.prefs['auto'] and not self.profiles.manual()):
                saved,opts=self.options()
                if saved.get(net[1])==net and opts.get(net[1],(False,))[0]:
                    return self.connect(g,after,net,auto=True)
            return
        # A requested ON can select an allowed AP without claiming any
        # retained lease. The privileged empty-port guard still applies.
        self.explicit_on=True
        try:
            return self.idle(g,s)
        finally:
            self.explicit_on=False

    def off(self,g):
        s=self.sample(g)
        if self.off_pending:
            self.log('power',phase='preflight' if radio_allowed(s) else 'guard',op=g,state=s,enabled=False)
        if s.get('survey') and radio_allowed(s) and (not s['survey']['disabled'] or s.get('running')):
            if self.off_pending or self.clock()>=self.radio_retry:
                self.radio_retry=self.clock()+60
                self.off_pending=False
                self.op(g,'radio_off',**self.lease_guard(s))
                s=self.sample(g)
        elif self.off_pending and radio_allowed(s):
            self.off_pending=False
            if s.get('running') is not False or s.get('net'):
                self.op(g,'leave',**self.lease_guard(s))
                for i in range(3):
                    s=self.sample(g)
                    if radio_allowed(s) and not s['net'] and s.get('running') is False:
                        break
                    if i<2:
                        self.sleep(g,.45)
        ok=bool(radio_allowed(s) and not s['net'] and s.get('running') is False)
        if 'survey' in s:
            ok=ok and bool(s['survey'] and s['survey']['disabled'] and not s['survey']['device_running'])
        if ok!=self.power_confirmed or not ok and not self.off_failed:
            self.log('power',op=g,state=s,phase='confirmed' if ok else 'failed',enabled=False)
        if ok:
            self.aps=[]
            self.scan_time=None
            self.source='unknown'
            self.partial=self.cached=False
        self.power_confirmed=ok
        repeated=self.off_failed
        self.off_failed=not ok
        self.publish(g,'disabled' if ok else 'status' if repeated else 'power_failed',s)

    def selection_sample(self,g):
        # A manual selection may arrive during a failed helper read.
        # Re-read only, with the original operation and policy generation.
        rev=self.revision
        boot=self.boot
        deadline=self.clock()+3
        self.auto_revision=rev
        self.binding_until=deadline
        try:
            while True:
                s=self.sample(g)
                if self.clock()>deadline or self.revision!=rev or self.boot!=boot:
                    return dict(s,present=False)
                if not read_gap(s) or self.clock()>=deadline:
                    return dict(s,present=False) if read_gap(s) else s
                self.sleep(g,min(.2,deadline-self.clock()))
        finally:
            self.binding_until=None

    def work(self,g,kind,args):
        if kind in ('poll','sync','refresh'):
            return self.dispatch_work(g,kind,args)
        # Journal on the serial worker, never on the GTK thread. No arguments.
        trace=self.command_trace=dict(sent=False,outcome='skipped',state={})
        self.log('intent',op=g,action=kind,phase='requested')
        try:
            self.guard(g)
            self.log('command',op=g,action=kind,phase='preflight',policy_rev=self.revision,
                     enabled=self.prefs['enabled'],pending=self.policy_busy())
            return self.dispatch_work(g,kind,args)
        except Cancelled:
            trace['outcome']='cancelled'
            raise
        except Exception:
            trace['outcome']='exception'
            raise
        finally:
            self.command_trace=None
            self.log('command',op=g,action=kind,phase='observed',reason=trace['outcome'],
                     sent=trace['sent'],state=trace['state'])

    def dispatch_work(self,g,kind,args):
        self.guard(g)
        if self.at_start:
            if kind in ('poll','scan','refresh'):
                if self.pick_first(g):
                    return
            elif kind in ('join','join_profile') and len(args)==(1 if kind=='join' else 2):
                # Same explicit choice after process loss may finish the
                # pending observation. Never redirect a new choice.
                current=self.sample(g)
                if current.get('net')==args[0] and self.pick_first(g):
                    return
                self.forget_first()
            elif kind not in ('sync','check'):
                self.forget_first()
        if kind not in ('poll','scan','refresh','check'):
            self.route_extension=None
        if kind=='sync':
            with self.cv:
                forget,resume=self.forgot,self.clear_auto_pause
                self.forgot=self.clear_auto_pause=False
            if forget:
                self.clear_late()
            if resume and self.prefs['auto'] and not self.profiles.manual():
                self.clear_join_pause()
            self.scan_due=0
            self.log_policy(g)
            return self.publish(g,'status',self.sample(g))
        if self.join_pause=='retry' and self.clock()>=self.next_try:
            self.clear_join_pause()
        if kind!='poll':
            self.fallback=None
        if kind in ('power_off','power_on'):
            return self.power(g,kind=='power_on')
        if kind=='check':
            s=self.sample(g)
            if not self.prefs['external'] or not self.prefs['enabled'] or not ready(s):
                return self.publish(g,'offline',s)
            if not s.get('survey'):
                return self.publish(g,'checked',s,checks={'probe':'unknown'})
            self.manual_check=self.watch.request(s)
            return self.publish(g,'status',s)
        if kind in ('preference','profile','forget'):
            # Synchronous entry point, including the offline controller.
            with self.policy_lock:
                self._store(kind,args)
        if kind=='preference':
            k,v=args
            if k=='auto' and v and not self.profiles.manual():
                self.clear_join_pause()
            self.log('preference',op=g,phase=k,enabled=v)
            self.log_policy(g)
            self.scan_due=0
        elif kind=='profile':
            net,allow,prio=args
            self.log('preference',op=g,subject=net,enabled=allow,priority=prio)
        elif kind=='forget':
            self.clear_late()
        elif kind=='resume':
            self.clear_join_pause()
            self.profiles.manual(False)
            self.blocked=False
            self.next_try=self.scan_due=0
            self.penalties.clear()
            self.log('pause',manual=False,op=g)
            if not self.prefs['auto']:
                # Only release the explicit pause. Do not select or enable.
                return self.publish(g,'status',self.sample(g))
        if kind=='poll' and self.clock()>=self.smf_due:
            rc,val=command(['/usr/bin/svcs','-H','-o','state','svc:/site/ax101:default'],2)
            self.smf=val.strip() if not rc and val.strip() in ('online','offline','disabled','maintenance') else 'unknown'
            self.smf_due=self.clock()+45
        if not self.prefs['enabled']:
            if kind=='check':
                return self.publish(g,'offline',self.sample(g))
            return self.off(g)
        self.scan_reason='manual' if kind=='scan' else 'visible' if self.visible else 'auto'
        if kind in ('scan','refresh'):
            s=self.sample(g)
            if not safe(s) and not (s.get('net') and radio_allowed(s)):
                return self.publish(g,'unavailable',s)
            if s.get('net') and s.get('survey'):
                self.finish_late(g,s)
                if kind=='refresh' and not self.prefs['refresh']:
                    return self.publish(g,'status',s)
            elif self.late or (self.last_good and not s['net']) or (s.get('net') and not ready(s) and
                    (self.unusable_since is None or self.clock()-self.unusable_since<24)):
                return super().work(g,'poll',())
            if kind=='refresh':
                if self.scan_time is not None and self.clock()-self.scan_time<2:
                    return self.publish(g,'status',s)
                if (not s['net'] and self.prefs['auto'] and not self.profiles.manual()
                        and not self.blocked and self.clock()>=self.next_try):
                    self.scan_due=0
                    return super().work(g,'poll',())
            return self.discover(g,s)
        if kind in ('preference','profile','forget'):
            return self.publish(g,'status',self.sample(g))
        if kind=='leave':
            self.clear_join_pause()
            self.log('pause',op=g,manual=True)
            self.scan_due=0
            self.last_good=self.last_radio=None
        if kind in ('join','join_profile','join_open'):
            if not self.thread.is_alive():
                self.selection=self.revision
            choice=None
            if kind=='join_open':
                if len(args)!=2 or type(args[1])!=bool or target(*args[0])[2]!='none':
                    raise ValueError('open choice')
                choice=args[1]
                args=args[:1]
            selected=None
            if kind=='join_profile':
                selected=target(*args[1])
                args=(args[0],)+args[2:]
                if len(args) not in (1,3) or selected[2]!='wpa':
                    raise ValueError('profile choice')
            s=self.selection_sample(g)
            if not safe(s) or self.guard_error:
                return self.publish(g,'unavailable',s)
            net=target(*args[0])
            if net[2]=='none' and (len(args)!=1 or net[1] in self.profiles.all() or
                    self.profiles.displayed().get(net[1],net)!=net):
                return self.publish(g,'conflict',s)
            if not self.fresh(net) and not (s['net']==net and net[2]=='wpa'):
                return self.publish(g,'rescan',s)
            if selected is not None:
                _,choices=self.profiles.resolve(self.aps,self.profiles.all())
                if (net[2]!='wpa' or not self.fresh(net) or
                        selected not in choices.get(tuple(net),())):
                    return self.publish(g,'rescan',s)
            self.clear_join_pause()
            self.blocked=False
            self.retry=0
            self.penalties.pop(tuple(net),None)
            owner=selected or self.profile_for(net)
            self.saved_attempt=(net[2]=='wpa' and (len(args)==1 or args[1] is None)
                                and self.profiles.all().get(owner[1])==owner
                                and self.settings.profile(owner)[0])
            if net[2]=='none':
                if choice is None:
                    choice=self.settings.profile(net)[0]
                if not choice and net[1] in self.profiles.displayed():
                    self.save_consent(g,net,False)
            self.open_choice=choice
            self.selected_profile=selected
            try:
                return self.connect(g,s,*args)
            finally:
                self.open_choice=None
                self.selected_profile=None
                self.saved_attempt=False
        if kind=='renew':
            self.auto_revision=self.revision
            s=self.selection_sample(g)
            if not safe(s):
                return self.publish(g,'unavailable',s)
            if self.joining or self.binding_until is not None:
                return self.publish(g,'addressing',s)
            # A late notification after timeout is not an active command.
            # Only a new explicit request can supersede it.
            self.clear_late()
            return self.renew(g,s)
        return super().work(g,'poll' if kind=='resume' else kind,args)

    def fresh(self,net):
        return (not self.stale and self.scan_time is not None and 0<=self.clock()-self.scan_time<=45
                and any(a['net']==net for a in self.aps))
