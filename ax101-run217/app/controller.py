"""One worker owns every sample and mutation. GTK only enqueues intents."""
import json
from storage import save_guard, same_run, proven
import select
import subprocess
from axio import read_gap, ENV, first_port, admission, boot_key, response_evidence
import threading
import time
from axio import HELPER, command, target, usable, PENDING, access
from storage import derive,load_guard,persist_guard,guarded,mark,new_epoch

def invoke(action, **data):
    detail={}
    rc,out=command(['/usr/bin/pfexec',HELPER,action],32,json.dumps(data).encode(),detail=detail)
    if rc:
        detail.setdefault('reason',reason(rc))
        return dict(rc=rc,stage='pfexec',**detail)
    try:
        return json.loads(out)
    except ValueError:
        return {'rc':125}

def scan_helper(cancelled,survey_run=None,repair=None,action='repair'):
    """Closing stdin cancels a scan or a pending guarded repair."""
    try:
        with subprocess.Popen(['/usr/bin/pfexec',HELPER,'scan' if repair is None else action],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              cwd='/',env=ENV,close_fds=True) as proc:
            try:
                end=time.monotonic()+32
                msg={'watch':True}
                if repair is not None:
                    msg.update(repair)
                if survey_run is not None:
                    msg['survey_run']=survey_run
                proc.stdin.write(json.dumps(msg,separators=(',',':')).encode('ascii')+b'\n')
                proc.stdin.flush()
                while not select.select([proc.stdout],[],[],.15)[0]:
                    if cancelled() or time.monotonic()>=end:
                        break
                proc.stdin.close()
                proc.stdin=None
                out=proc.communicate(timeout=max(1,end-time.monotonic()))[0]
                if proc.returncode:
                    return dict(rc=proc.returncode,stage='pfexec')
                return json.loads(out)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                return dict(rc=124,stage='pfexec',reason='timeout')
    except (OSError,ValueError):
        return dict(rc=125,stage='pfexec',reason='exception')

def reason(rc):
    return {124:'timeout',125:'exception',126:'permission',127:'missing'}.get(rc,'exit')

class Cancelled(Exception):
    pass

# The helper retains a 30 s proof from WPA. Count controller time from
# before dispatch, so a slow privileged call can only shorten that window.
BIND_WAIT=16.0
TICKET_LIFETIME=30.0


class JoinPlan:
    """Worker-local only. Never serialize or log the selected key."""
    def __init__(self,net,auto,saved,owner,pmk,remember,change,strict,prior,start):
        self.net,self.auto,self.saved,self.owner,self.pmk=net,auto,saved,owner,pmk
        self.remember,self.change,self.strict=remember,change,strict
        self.prior,self.start=prior,start
        self.ticket=self.witness=self.pre_client=None
        self.stopped=False
        self.uncertain=False
        self.consent={}
        self.ports=0
        self.observed=None
        self.committed=self.save_error=False
        self.rejected_ack=None
        self.vacancy_seen=False
        self.floor=[0,0,0]

    def continuous(self,a,boot):
        if not self.witness:
            return True
        if not self.pre_client or boot!=self.boot:
            return False
        agent,primary,_=self.pre_client
        if (a.get('agent_id') and a['agent_id']!=agent or
                a.get('epoch') not in (None,0,1) or
                self.observed and any(a.get(k) is not None and a[k]!=v
                    for k,v in zip(('epoch','started_ns'),self.observed))):
            return False
        rc=a.get('rcs',{}).get('dhcp')
        if rc==0:
            current=[a.get('dhcp_'+k) for k in ('sent','recv','bad')]
            if (self.vacancy_seen or a.get('client_attached') is False
                    or a.get('primary',primary)!=primary or any(type(n) is not int or
                    not old<=n<2**32 for n,old in zip(current,self.floor))):
                return False
            self.floor=current
        if read_gap(a):
            return True  # Wait only. Caller must obtain another sample.
        if (a.get('managed') or a.get('client_unsafe') or a.get('duplicate_flag')
                or a.get('other_default') or a.get('config') not in ('dhcp','missing')
                or rc not in (0,2)):
            return False
        if rc==2:
            self.vacancy_seen=True
            return a.get('client_attached') is False and not a.get('agent_id')
        if a.get('client_attached') is not True or a.get('agent_id')!=agent:
            return False
        if a.get('lease')=='BOUND' and a.get('ack_id') and not response_evidence(a):
            if self.rejected_ack and self.rejected_ack!=a['ack_id']:
                return False
            self.rejected_ack=a['ack_id']
        return True

class Controller:
    def __init__(self,profiles,notify,log,call=invoke,clock=time.monotonic,pause=None):
        self.profiles,self.notify,self.log=profiles,notify,log
        self.call,self.clock,self.pause=call,clock,pause
        self.cv=threading.Condition()
        self.pending=None
        self.retiring=None
        self.drop_target=self.drop_receipt=None
        self.previous_port=None
        self.active=None
        self.seq=0
        self.closed=False
        self.retry=0
        self.next_auto=0
        # A stale lease must stay unconfirmed across retries, cancellation
        # and the next idle poll, not just during one call to _join.
        self.guard_path=profiles.new/'lease-pending'
        self.guard_error=False
        try:
            self.pending_lease=load_guard(self.guard_path)
        except (OSError,ValueError) as e:
            self.pending_lease=None
            self.guard_error=True
            self.log('failure',phase='guard',exc=type(e).__name__)
        self.boot=getattr(log,'boot','')
        self.period=4
        self.saw_prebound=False
        self.outage_since=None
        self.warned=False
        self.last_idle=None
        self.idle_at=0
        self.blocked=False
        self.joining=False
        self.binding_until=None
        self.start_target=None
        self.route_extension=None
        self.departure=None
        # Only the worker owns this one-shot notification. No key, no
        # persistence and no replay after restart or a different intent.
        self.clear_late()
        self.thread=threading.Thread(target=self.worker,name='ax101-serial',daemon=False)

    def submit(self,kind,*args):
        with self.cv:
            req=(kind,args)
            if self.closed or req==self.pending or (req==self.active and not self.pending):
                return
            if kind in ('scan','check') and (self.joining or self.pending or (self.active and self.active[0] not in ('poll','sync'))):
                return
            self.seq+=1
            self.pending=req
            self.cv.notify_all()
            return True

    def close(self):
        with self.cv:
            self.closed=True
            self.pending=None
            self.seq+=1
            self.cv.notify_all()

    def valid(self,g):
        return not self.closed and g==self.seq

    def guard(self,g):
        if not self.valid(g):
            raise Cancelled()

    def sleep(self,g,d):
        if self.pause:
            self.pause(d)
        else:
            with self.cv:
                self.cv.wait_for(lambda:not self.valid(g),timeout=d)
        self.guard(g)

    def op(self,g,name,_receipt=None,**data):
        self.guard(g)
        start=self.clock()
        scope=(g,self.boot,getattr(self,'revision',None))
        if self.drop_receipt and self.drop_receipt[0]!=scope:
            self.drop_receipt=None
        if name in ('radio_off','leave') and data.get('lease_stamp'):
            data['stop_boot']=self.boot
        if name=='drain':
            from priv import digest
            self.drop_receipt=None
            data['destination']=digest(self.drop_target or data.get('net'))
        elif self.drop_receipt and name in ('status','fresh','wpa','open'):
            data['stopped']=self.drop_receipt[1]
        if (name in ('drain','renew') and ('client_proof' in data or 'lease_proof' in data)
                and self.call is invoke):
            def cancel_drop():
                return not self.valid(g) or not self.retiring or not self.retiring()
            if cancel_drop():
                return dict(rc=16,stage='guard')
            r=scan_helper(cancel_drop,repair=data,action=name)
        elif name in ('wpa','open') and ('boot_key' in data or 'stopped' in data or 'resume_key' in data) and self.call is invoke:
            def cancel_radio():
                return (not self.valid(g) or not self.prefs['enabled'] or self.pending is not None
                        or self.policy_busy() or self.revision!=self.auto_revision
                        or self.start_target and not self.start_target()
                        or name=='open' and data['auto'] and not self.permit_open(data['net']))
            if cancel_radio():
                raise Cancelled()
            r=scan_helper(cancel_radio,repair=data,action=name)
        elif name=='status' and (self.joining or self.binding_until is not None) and self.call is invoke:
            def cancel_status():
                return (not self.valid(g) or
                        self.binding_until is not None and
                        (self.clock()>self.binding_until or self.revision!=self.auto_revision
                         or self.policy_busy() or self.pending is not None))
            r=scan_helper(cancel_status,repair=data,action='status')
        elif name=='fresh' and ('empty_proof' in data or 'boot_ticket' in data) and self.call is invoke:
            def cancel_start():
                if (not self.valid(g) or 'boot_ticket' in data and
                        (self.binding_until is None or self.clock()>self.binding_until)):
                    return True
                if self.restore_sample:
                    return not self.source_authorized(*self.restore_sample)
                return (self.start_target and not self.start_target()
                        or not self.prefs['enabled'] or self.revision!=self.auto_revision
                        or self.policy_busy() or self.pending is not None)
            if cancel_start():
                raise Cancelled()
            r=scan_helper(cancel_start,repair=data,action='fresh')
        elif name=='repair' and self.call is invoke:
            def cancel_repair():
                return (not self.valid(g) or self.revision!=self.path_revision or
                        self.pending is not None or not self.prefs['external'] or
                        not self.repair_allowed(self.repair_sample,self.path_revision))
            if cancel_repair():
                raise Cancelled()
            r=scan_helper(cancel_repair,repair=data)
        elif name=='scan' and self.call is invoke:
            r=scan_helper(lambda:not self.valid(g),data.get('survey_run'))
        else:
            r=self.call(name,**data)
        if name in ('drain','wpa','open') and not r['rc'] and r.get('stopped'):
            self.drop_receipt=(scope,r['stopped'])
        elif name in ('fresh','radio_off','radio_on','leave'):
            self.drop_receipt=None
        elif name=='status' and self.drop_receipt and not r['rc']:
            state=r.get('state',{})
            if state and not state.get('own_drop') and not state.get('drop_wait'):
                self.drop_receipt=None
        # A caller can cancel while an already dispatched helper runs.
        # Commit only its lease receipt before discarding the notification.
        if _receipt is not None and not r['rc']:
            _receipt(r)
        elapsed=int((self.clock()-start)*1000)
        if r.get('drop_rc') is not None and not r.get('drop_skipped'):
            self.log('call',op=g,action='drop',rc=r['drop_rc'])
        if name!='status' or self.joining or r['rc'] or elapsed>=1000:
            self.log('call',op=g,action=name,rc=r['rc'],ms=elapsed,
                     stage=r.get('stage','helper'),reason=r.get('reason',reason(r['rc']) if r['rc'] else 'ok'),
                     errno=r.get('errno'),ipc_ms=r.get('ipc_ms'))
        self.guard(g)
        return r

    def record(self,g,s,issued=False,confirmed=False,move=None):
        self.guard(g)
        self.store_lease(s,issued,confirmed,move)

    def store_lease(self,s,issued=False,confirmed=False,move=None,client=None,next_port=None,boot_bound=False,departure=None):
        import secrets
        salt=secrets.token_hex(32)
        net=s['net']
        proof=dict(salt=salt,source=mark(salt,net if confirmed else None),
            target=mark(salt,net),ess=mark(salt,net[::2]),strict=True,
            run=[s['epoch'],s['started_ns']],boot=self.boot,issued=issued,
            confirmed=confirmed,lease=mark(salt,s.get('lease_id','')))
        # Negative evidence only. Keep the opaque fingerprint across the
        # empty port, acceptance, a Tray restart and late observations.
        old=self.pending_lease or {}
        if self.departure and net==self.departure[0]:
            proof['prior_ack']=self.departure[1]
        elif old.get('prior_ack') and same_run(old,s,self.boot):
            proof['prior_ack']=old['prior_ack']
        if move is not None:
            proof['move']=move
        if client:
            proof['client']=client
        if boot_bound:
            proof['boot_bound']=True
            if s.get('lease')=='BOUND' and not response_evidence(s) and client.get('transaction'):
                proof['cached_ack']=client['transaction']
        if departure:
            proof['departure']=departure
        if next_port:
            proof['next_port']=next_port
        try:
            self.pending_lease=save_guard(self.profiles.new,proof)
        except (OSError,ValueError):
            self.guard_error=True
            raise

    def client_receipt(self,s,move):
        # Capture the source profile BEFORE dispatch. Never turn a later
        # appearance of a saved profile into authority for this START.
        import secrets
        salt=secrets.token_hex(32)
        origin=(self.owner_stamp(s,salt) if hasattr(self,'owner_stamp')
                and not getattr(self,'temporary_entry',False) else None)
        leaving=(getattr(self,'manual_entry',None)==s['net'] or
                 s['net'][2]=='none' and self.joining and self.permit_open(s['net']))
        exit_mark=self.exit_stamp(s,salt) if leaving and not origin else None
        if not origin and not exit_mark and leaving and getattr(self,'witnessed_entry',False):
            exit_mark=self.session_stamp(s,salt)
        radio=[s.get(k) for k in ('net','epoch','started_ns','stops','fw_faults','fw_file')]
        def accepted(reply):
            client=None
            if reply.get('client_stamp') and reply.get('agent_id'):
                client=dict(salt=salt,origin=origin or '',run_key=mark(salt,radio),
                            stamp=reply['client_stamp'],agent=mark(salt,reply['agent_id']),
                            sent=0,recv=0,bad=0,bound='',primary=None,lost=False)
                if exit_mark:
                    client['exit']=exit_mark
            self.previous_port=s['net'] if client else None
            cold=reply.get('boot_bound') is True
            limited=reply.get('departure')
            if limited and (not origin or self.owner_stamp(s,salt,previous=True)!=origin):
                return
            if (cold or limited) and client:
                from storage import client_observation
                client=client_observation(client,s)
            self.store_lease(s,issued=True,move=move,client=client,boot_bound=cold,departure=limited)
        return accepted

    def observe_client(self,proof,s):
        # Persist only changes. Once continuity is lost, observing a new
        # plausible SELECTING or BOUND cannot resurrect the right to DROP.
        c=proof.get('client')
        if not c or c['lost'] and not c.get('vacated'):
            return
        from storage import client_observation,separated
        from priv import drained
        # A first ACK can arrive after a profile edit, pause or revocation,
        # even if no more radio commands are pending. Do not promote the
        # stale selection or let a subsequent restart resurrect its rights.
        stale=False
        if proof.get('boot_bound') and s.get('net') and c.get('origin'):
            try:
                stale=(self.owner_stamp(s,c['salt'],previous=True)!=c['origin'] or
                       not self.prefs['enabled'] or
                       self.profiles.manual() and getattr(self,'manual_entry',None)!=s['net'])
            except (OSError,ValueError,TypeError,KeyError):
                stale=True
        if stale or proof.get('departure') and s.get('net'):
            v=dict(c,lost=True)
        elif c.get('vacated'):
            v=c.copy()
            if not drained(s,s.get('net'),proof['run']):
                v.pop('vacated')
        elif s.get('net'):
            # A local recovery observes at most ONE fresh transaction.
            # An EXTEND timeout, a later poll after restart, or a stale
            # ACK cannot supply the evidence to replace a lease.
            from priv import missing_route
            ext=self.route_extension
            local=bool(ext and ext['stamp']==c['stamp'] and
                       ext['old']==c.get('transaction') and
                       0<=self.clock()-ext['time']<=30 and missing_route(s))
            v=client_observation(c,s,proof.get("confirmed"),proof.get("refresh"),local,proof.get('cached_ack'))
            if ext and (not missing_route(s) or v['lost']):
                self.route_extension=None
            if proof.get('confirmed') and drained(s,s['net'],proof['run']):
                v['vacated']=True
        else:
            v=separated(c,s,self.source_network(proof))
        if v!=c:
            try:
                updated=dict(proof,client=v)
                if (proof.get('boot_bound') and s.get('lease')=='BOUND' and not response_evidence(s)
                        and v.get('transaction')):
                    updated['cached_ack']=v['transaction']
                self.pending_lease=save_guard(self.profiles.new,updated)
            except (OSError,ValueError):
                self.guard_error=True
                raise

    def source_network(self,proof):
        # Match the original target without persisting an SSID or BSSID.
        if self.previous_port and mark(proof['salt'],self.previous_port)==proof['target']:
            return self.previous_port
        for net in self.profiles.all().values():
            if mark(proof['salt'],net)==proof['target']:
                return net
        return None

    def restart(self,g,s,vacant=False):
        # Always constrain START to an independently empty port. The
        # helper must refuse even a busy port with a plausible BOUND.
        # Never overwrite pending evidence from an idle observation.
        from priv import drained,generation
        if not self.joining and vacant and not drained(s,s['net'],generation(s)):
            return dict(rc=17,stage='guard')
        move=dict(spent=True) if vacant else None
        self.record(g,s,move=move)
        self.log('before_dhcp',op=g,state=s,phase='fresh')
        return self.start_empty(g,s,move)

    def start_empty(self,g,s,move):
        # A request is not a START. The privileged helper must independently
        # reproduce vacancy *and* this exact probe before changing the LIF.
        from priv import probe_key,generation
        gen=generation(s)
        accepted=(self.client_receipt(s,move) if move else
                  lambda _:self.record(g,s,issued=True))
        return self.op(g,'fresh',net=s['net'],generation=gen,
                       empty_config=s['config'],empty_proof=probe_key(s),_receipt=accepted)

    def extend_address(self,g,s,accepted=None,**scope):
        return self.op(g,'renew',net=s['net'],_receipt=accepted,
                       **({'generation':[s['epoch'],s['started_ns']]} if 'epoch' in s else {}),**scope)

    def legacy_address(self,g,s):
        # Compatibility for the non-native injection interface only.
        if self.call is invoke or 'epoch' in s:
            return
        self.log('before_dhcp',op=g,state=s)
        r=self.op(g,'renew' if s.get('unconfirmed') or s['lease'] in PENDING else 'dhcp',net=s['net'])
        if r['rc']:
            self.log('dhcp_error',op=g,rc=r['rc'],state=s)

    def sample(self,g):
        r=self.op(g,'status')
        s=r.get('state') if not r['rc'] else None
        if not s:
            s={'present':False,'net':None}
        if s.get('abi') is False:
            s=dict(s,present=False)
        if s.get('resume_key') and s.get('resume_boot')!=self.boot:
            s=dict(s,config='unknown',resume_key=None,present=False)
        if 'epoch' in s and read_gap(s):
            s=dict(s,unconfirmed=True,partial_read=True)
        if self.late and self.clock()>=self.late[2]:
            # Expiry ends the mutation hold, never the DHCP proof.
            # A paused interactive request loses its authority at expiry.
            if self.late_from_pause:
                self.clear_late()
            else:
                self.late_notice=self.late[:2]
                self.late=None
        pending_notice=self.late or self.late_notice
        if pending_notice and s['present']:
            # Failure to read a route or service is neither readiness nor
            # proof that the AP or network manager has changed.
            takeover=s['managed'] and not s.get('rcs',{}).get('nwam')
            if (s['net']!=pending_notice[0] or takeover or
                    (self.late_run and self.late_run!=[s.get('epoch'),s.get('started_ns')]) or
                    s['config'] not in ('missing','dhcp','unknown')):
                self.clear_late()
        if self.guard_error:
            s=dict(s,present=False,unconfirmed=True)
        pending=self.pending_lease
        # PRE_BOUND is evidence only for an uninterrupted observation of
        # this exact AP. Never carry it through loss, restart or a third AP.
        previous=self.saw_prebound
        self.saw_prebound=False
        if 'epoch' in s:
            self.period=1.25 if s.get('net') else 2
            previous=(pending or {}).get('prior_ack')
            if (previous and s.get('ack_id') and same_run(pending,s,self.boot)
                    and mark(previous[0],s['ack_id'])==previous[1]):
                # The agent can expose a previous complete snapshot after
                # dispatch. Never bind its transaction, publish it as ready
                # or permit a second mutation while that is all we see.
                s=dict(s,ack_id='',ack_match=False,ack_address_match=False,client_busy=True)
            if s['present'] and pending and pending.get('client'):
                self.observe_client(pending,s)
                pending=self.pending_lease
            if s['present'] and s.get('net') and not s.get('managed'):
                same=same_run(pending,s,self.boot)
                rechecking=(same and (pending.get('client',{}).get('reboot') or
                            pending.get('boot_bound') and pending.get('client') and not pending.get('confirmed'))
                            and not pending['client']['lost'] and s['lease']=='INIT_REBOOT')
                if not rechecking and (not same or (pending.get('issued') and s['lease']=='INIT_REBOOT')
                        or (pending.get('confirmed') and s['lease'] in PENDING)):
                    self.guard(g)
                    resume=(pending or {}).get('next_port')
                    if resume and not self.next_port_allowed(s,resume):
                        resume=None
                    self.store_lease(s,move=dict(spent=True) if (pending or {}).get('move') else None,
                                     next_port=resume)
                    pending=self.pending_lease
                    self.log('lease_pending',op=g,state=dict(s,unconfirmed=True))
                if pending.get('boot_bound'):
                    s=dict(s,boot_bound=not pending['client']['lost'])
                if not proven(pending,s,self.boot):
                    s=dict(s,unconfirmed=True)
                elif not pending.get('confirmed') and usable(s):
                    # Never synthesize a receipt on BOUND. Preserve a witnessed
                    # START across normal address/route changes and restarts.
                    self.guard(g)
                    client=pending.get('client')
                    self.store_lease(s,True,True,dict(spent=True) if client else None,client)
                    self.log('lease_confirmed',op=g,state=s)
                if s.get('unconfirmed') or self.joining:
                    self.period=1
            elif s.get('managed'):
                s=dict(s,unconfirmed=True)
        elif pending and pending.get('strict'):
            s=dict(s,present=False,unconfirmed=True)
        elif pending and s['present'] and guarded(pending,s):
            current=mark(pending['salt'],s['net'])
            if s['lease']=='PRE_BOUND' or (s['lease']=='BOUND' and previous==current):
                self.saw_prebound=current
            if (usable(s) and s['lease']=='BOUND' and
                    (new_epoch(pending,s) or previous==current)):
                self.guard_path.unlink()
                self.pending_lease=None
                self.saw_prebound=False
                self.log('lease_confirmed',op=g,state=s)
            else:
                s=dict(s,unconfirmed=True)
        observed=s
        if s.get('survey'):
            observed=dict(s,survey={k:v for k,v in s['survey'].items() if k!='age_ms'})
        if 'epoch' in s:
            observed={k:v for k,v in observed.items() if k not in
                      ('rx_age_ms','beacon','rx_crc','rx_bad','tx_fail','tx_code')}
        if self.joining or observed!=self.last_idle or self.clock()-self.idle_at>=60 or r['rc']:
            self.log('sample',op=g,state=s,rc=r['rc'])
            if not self.joining:
                self.last_idle=observed
                self.idle_at=self.clock()
        return s

    def publish(self,g,key,s,**extra):
        self.guard(g)
        self.notify(g,key,s,extra)

    def fail(self,g,key,s,auto):
        self.log('failure',op=g,phase=key,state=s)
        if auto:
            self.retry=min(self.retry+1,5)
            # An unanswered join cannot distinguish a bad key from AP loss.
            # Limit automatic attempts. A later manual selection starts a new epoch.
            if self.retry<3:
                self.next_auto=self.clock()+(4,12)[self.retry-1]
                self.publish(g,'backoff',s)
                return
            # After the fast cycle: one request after 5, 10, then 15 min.
            self.next_auto=self.clock()+(300,600,900)[min(self.retry-3,2)]
            if self.retry>3:
                return self.publish(g,'cooldown',s)
            return self.publish(g,key,s)
        self.blocked=True
        self.publish(g,key,s)

    def permit_open(self,net):
        return False

    def permit_profile(self,net,owner,pmk,auto,saved):
        return owner==net

    def start_check(self,g,net,owner,pmk,auto):
        return lambda:self.valid(g) and self.permit_profile(net,owner,pmk,auto,True)

    def move_target(self,net,owner,pmk,saved):
        # Without the Manager's live scan and policy, never drain a lease.
        return False

    def authorized(self,s,owner,pmk,starting=False):
        # The desktop manager may bind a saved owner to this verified RUN.
        pass

    def profile_for(self,net):
        return net

    def connect(self,g,s,net,password=None,remember=False,auto=False):
        self.guard(g)
        self.clear_late()
        self.joining=True
        self.drop_target=net
        self.departure=None
        if 'epoch' in s and s.get('net')!=net:
            previous=(self.pending_lease or {}).get('client') or {}
            if s.get('net') and s.get('ack_id'):
                import secrets
                salt=secrets.token_hex(32)
                self.departure=(net,[salt,mark(salt,s['ack_id'])])
            # A previous boot cannot identify the current agent by XID.
            # Keep same-boot exclusion. A new boot still requires its own
            # witness, response margin, matching options and usable path.
            elif (previous.get('transaction') and (not first_port(s) or
                    (self.pending_lease or {}).get('boot')==self.boot)):
                self.departure=(net,[previous['salt'],previous['transaction']])
        self.temporary_entry=self.witnessed_entry=False
        try:
            return self._join(g,s,net,password,remember,auto)
        finally:
            self.binding_until=None
            self.joining=False
            self.drop_target=self.drop_receipt=None
            self.departure=None
            self.temporary_entry=self.witnessed_entry=False
            self.start_target=None

    def _join(self,g,s,net,password,remember,auto):
        plan=self.prepare_join(g,s,net,password,remember,auto)
        if not isinstance(plan,JoinPlan):
            return
        self.guard(g)
        if plan.change or not plan.saved and plan.pmk:
            s=self.release_source(g,s,plan)
            if not s or not self.send_join(g,s,plan):
                return
        return self.complete_join(g,s,plan)

    def complete_join(self,g,s,plan):
        # Both a new selection and a recovered observation must pass the same
        # two port samples, policy check, lease decision and readiness tests.
        self.guard(g)
        s=self.await_port(g,s,plan)
        if not s or not self.commit_profile(g,s,plan):
            return
        self.guard(g)
        plan.end=self.clock()+24
        if plan.witness:
            plan.end=min(plan.end,plan.radio_at+TICKET_LIFETIME)
        plan.grace=self.clock()+4
        outcome=self.acquire_address(g,s,plan)
        if outcome:
            self.await_address(g,plan,*outcome)

    def prepare_join(self,g,s,net,password,remember,auto):
        net=target(*net)
        if net[2]=='none' and (password is not None or (auto and not self.permit_open(net))):
            return self.publish(g,'conflict',s)
        start=self.clock()
        if not s['present'] or s['managed'] or s['config'] not in ('missing','dhcp'):
            return self.fail(g,'unavailable',s,auto)
        switch_from=getattr(self,'switch_from',None)
        if auto and s['net'] and s['net']!=net and switch_from!=s['net']:
            return self.publish(g,'preserved',s)
        saved=password is None and net[2]=='wpa'
        pmk=None
        owner=self.profile_for(net)
        if net[2]=='wpa':
            if saved:
                try:
                    pmk=self.profiles.get(owner)
                except (OSError,ValueError,TypeError,KeyError,AttributeError):
                    # A profile can disappear/change between render and click.
                    # Use the normal pause path. Never fall back to an open join.
                    return self.fail(g,'failed',s,auto)
            else:
                pmk=derive(net,password)
        # A refused OFF/leave can leave the old port open after DROP.
        # Even choosing it again requires fresh WPA and a different RUN.
        change=s['net']!=net or bool(s.get('resume_key'))
        # A first join has no approved address object to displace. A
        # client appearing during WPA must not be inherited or stopped.
        strict='epoch' in s
        prior=[s.get('epoch'),s.get('started_ns')]
        if (strict and not auto and s.get('net') and s.get('unconfirmed')
                and s.get('port_valid') and s.get('rcs',{}).get('dhcp')!=2):
            # Neither a re-click on this row nor a different security
            # mode can bypass ownership checks on an occupied source.
            if not (self.pending_lease or {}).get('move') or not pmk or not change:
                return self.publish(g,'client_unknown',s)
        if not strict and change and (s['ip'] or s.get('lease_id') or self.pending_lease):
            self.guard(g)
            # Never replace an unresolved guard with a newly trusted source.
            if not self.pending_lease or not guarded(self.pending_lease,s) and s.get('lease_id'):
                self.pending_lease=persist_guard(self.profiles.new,s,net,getattr(self.log,'boot',''))
            self.saw_prebound=False
            self.log('lease_pending',op=g,state=s)
        plan=JoinPlan(net,auto,saved,owner,pmk,remember,change,strict,prior,start)
        plan.switch_from=switch_from
        return plan

    def release_source(self,g,s,plan):
        # Preflight and at most one retirement. No radio command here.
        net,auto,pmk=plan.net,plan.auto,plan.pmk
        saved,owner,strict=plan.saved,plan.owner,plan.strict
        change,switch_from,prior=plan.change,plan.switch_from,plan.prior
        no_source=not s['net']
        ticket=pre_client=None
        consent={}
        # Even on the same AP, an explicit key edit must go through the
        # stop, WPA and port-valid path before replacing a stored key.
        # Snapshot before callbacks. A change at the joining notification
        # must leave even the original, still usable lease untouched.
        if strict and saved:
            self.start_target=self.start_check(g,net,owner,pmk,auto)
        elif strict and pmk and hasattr(self,'session_stamp'):
            self.start_target=self.start_check(g,net,owner,pmk,auto,saved=False)
        self.log('before_join',op=g,state=s)
        self.publish(g,'joining',s)
        if pmk:
            try:
                valid=self.permit_profile(net,owner,pmk,auto,saved)
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                valid=False
            if not valid or self.start_target and not self.start_target():
                return self.publish(g,'rescan',s)
        if auto and net[2]=='none':
            if not strict or not self.permit_open(net):
                return self.publish(g,'rescan',s)
            consent=dict(open_grant=net)
        # A missing receipt never authorizes client retirement. Keep
        # first-join empty_proof mandatory even following explicit ON.
        power_choice=(getattr(self,'explicit_on',False)
                      and not (self.pending_lease or {}).get('client'))
        if s.get('resume_key'):
            if self.boot!=s.get('resume_boot') or self.guard_error or not self.fresh(net):
                return self.publish(g,'client_unknown',s)
            # No client to retire. Never reuse the previous profile's
            # restoration or transfer rights for this new decision.
            plan.consent=dict(consent,resume_key=s['resume_key'],resume_boot=self.boot)
            return s
        elif first_port(s):
            gate=admission(s)
            if gate not in ('boot_wait','vacant') or self.guard_error:
                return self.publish(g,'client_busy' if s.get('client_busy') else 'client_unknown',s)
            consent.update(boot_key=boot_key(s),boot_sent=s.get('dhcp_sent',-1))
            if gate=='boot_wait':
                pre_client=(s['agent_id'],s['primary'],s['dhcp_sent'])
        elif (strict and no_source and not power_choice and s.get('port_valid') is False
                and s.get('rcs',{}).get('dhcp')!=2):
            def chosen():
                if not pmk:
                    return not auto or self.permit_open(net)
                return self.move_target(net,owner,pmk,saved) and (
                    not auto or self.permit_profile(net,owner,pmk,True,saved))
            after=self.detach_client(g,s,chosen,net if pmk else None)
            if after is None:
                return
            consent.update(after)
            if auto and saved and owner==net:
                self.remember_next_port(g,s,net)
                if not chosen():
                    return self.publish(g,'rescan',s)
        current=(self.pending_lease or {}).get('client')
        if (strict and current and s.get('net') and (switch_from or not change)):
            # Optional failover and a key edit must not carry a live
            # DHCP client across WPA. Neither may use a restore grant.
            def permitted():
                if auto and not (self.prefs['switch'] and self.prefs['external']
                                 and self.prefs['auto'] and switch_from==s['net']):
                    return False
                if not pmk:
                    return auto and self.permit_open(net)
                return self.move_target(net,owner,pmk,saved) and (
                    not auto or self.permit_profile(net,owner,pmk,True,saved))
            if not usable(s) or not permitted():
                return self.publish(g,'client_unknown',s)
            token=self.finish_source(g,s,permitted,net,transfer=auto)
            if not token:
                return self.publish(g,'client_unknown',self.sample(g))
            consent.update(transfer_token=token,old_run=prior)
        elif (change and not auto and strict and s.get('ack_id') and usable(s)
                and not s.get('tentative') and not s.get('leaving')):
            from priv import probe_key,drained
            def chosen():
                if pmk:
                    return self.move_target(net,owner,pmk,saved)
                return (self.valid(g) and self.revision==self.auto_revision and self.fresh(net)
                    and not self.pending and not self.policy_busy() and self.prefs['enabled']
                    and net[1] not in self.profiles.all()
                    and self.profiles.displayed().get(net[1],net)==net)
            if not chosen():
                return self.publish(g,'rescan',s)
            ticket=self.move_ticket(s)
            # A freshly minted restoration ticket cannot supersede a
            # revocation of the profile that actually issued START.
            if ticket and current and not self.original_client(s,current):
                return self.publish(g,'client_unknown',s)
            if ticket is None and current:
                # An expired mobile binding cannot restore the source.
                # Its own witnessed request can still be ended once.
                closed=self.finish_source(g,s,chosen,net)
                if not closed:
                    return self.publish(g,'client_unknown',self.sample(g))
                consent.update(drained_from=s['net'],old_run=prior,old_proof=closed)
            elif ticket is None:
                if not pmk:
                    return self.publish(g,'client_unknown',s)
                # No restoration right (e.g. explicit-only source).
                # Preserve its address until a guarded WPA command runs.
                consent.update(held_source=probe_key(s),old_run=prior)
            else:
                self.log('before_dhcp',op=g,state=s,phase='drain')
                def retired(reply):
                    if reply.get('proof'):
                        self.store_lease(s,move=ticket)
                self.retiring=lambda:(self.source_authorized(s,ticket)
                    and chosen())
                try:
                    old=self.op(g,'drain',net=s['net'],generation=prior,proof=probe_key(s),
                                _receipt=retired,**self.lease_guard(s))
                finally:
                    self.retiring=None
                if old['rc'] or not old.get('proof'):
                    actual=self.sample(g)
                    # A timeout can precede the final dhcpagent state
                    # change. Only observe the original source for a
                    # bounded grace period. No replay of DROP or WPA.
                    possible=(old.get('stage')!='guard' and
                              (old.get('stage') in ('drop','drain') or old['rc'] in (124,125)))
                    until=self.clock()+3
                    while (possible and old['rc'] in (124,125) and self.clock()<until
                           and self.source_authorized(actual,ticket)
                           and not drained(actual,s['net'],prior)
                           and actual.get('config') in ('dhcp','missing')
                           and not actual.get('managed') and not actual.get('leaving')
                           and (not actual.get('ack_id') or actual['ack_id']==s.get('ack_id'))):
                        self.sleep(g,.25)
                        actual=self.sample(g)
                    if possible and drained(actual,s['net'],prior):
                        self.record(g,s,move=ticket)
                        return self.restore_source(g,actual)
                    return self.publish(g,'rescan',actual)
                consent.update(drained_from=s['net'],old_run=prior,old_proof=old['proof'])
                if not chosen() or not self.source_authorized(s,ticket):
                    return self.restore_source(g,self.sample(g))
        elif (change and not auto and strict and pmk and s.get('net')
              and (self.pending_lease or {}).get('move')):
            # A second manual selection may supersede the first DROP.
            # It must obtain a new proof of the same, still empty port.
            from priv import probe_key,drained
            ticket=self.pending_lease['move']
            if not drained(s,s['net'],prior):
                # An in-flight owned request is distinct from a spent
                # restoration budget. Only a new explicit intent can
                # retire it, after checking target and client again.
                chosen=lambda:self.move_target(net,owner,pmk,saved)
                if current and not self.move_ticket(s):
                    closed=self.finish_source(g,s,chosen,net)
                    if not closed:
                        return self.publish(g,'client_unknown',self.sample(g))
                    s=self.sample(g)
                    if not drained(s,s['net'],prior) or probe_key(s)!=closed:
                        return self.publish(g,'client_unknown',s)
                    ticket=dict(spent=True)
                else:
                    result=self.retire(g,s,chosen)
                    if result is None:
                        return
                    s,ticket=result
            if ticket.get('spent') or not self.source_authorized(s,ticket):
                # An earlier DHCP refusal cannot authorize a retry, but
                # cannot veto a NEW explicit choice from an empty port.
                ticket=None
            if not self.move_target(net,owner,pmk,saved):
                if ticket:
                    return self.restore_source(g,s)
                return self.publish(g,'rescan',s)
            consent.update(drained_from=s['net'],old_run=prior,old_proof=probe_key(s))
        plan.ticket,plan.consent,plan.pre_client=ticket,consent,pre_client
        if pre_client:
            plan.floor[0]=pre_client[2]
        return s

    def send_join(self,g,s,plan):
        # Revalidate selection after any asynchronous retirement.
        net,auto,pmk=plan.net,plan.auto,plan.pmk
        saved,owner,change=plan.saved,plan.owner,plan.change
        ticket,consent,switch_from=plan.ticket,plan.consent,plan.switch_from
        witness=None
        uncertain=False
        if self.start_target and (not self.start_target() or not self.permit_profile(net,owner,pmk,auto,saved)):
            if ticket:
                return self.restore_source(g,self.sample(g))
            return self.publish(g,'rescan',self.sample(g))
        radio_at=self.clock()
        initial_boot=self.boot
        plan.stopped=bool(self.drop_receipt or consent.get('resume_key'))
        if (auto and saved and pmk and owner==net and plan.pre_client
                and 'boot_key' in consent and hasattr(self,'note_first')):
            self.note_first(s,net,consent,radio_at)
        r=self.op(g,'wpa' if pmk else 'open',net=net,pmk=pmk,auto=auto,**consent,
                  **({'switch_from':switch_from} if auto and switch_from else {}))
        if ticket:
            rejected=r.get('stage')=='guard' or r['rc'] in (2,4,5,16,17,18,126,127)
            phase=('not_sent' if r.get('stage')=='guard' else 'rejected' if rejected
                   else 'uncertain' if r['rc'] else 'issued')
            self.log('handover',op=g,phase=phase,rc=r['rc'])
            if rejected:
                return self.restore_source(g,self.sample(g))
        if 'boot_key' in consent and not r['rc'] and r.get('boot_ticket'):
            witness={k:r[k] for k in ('boot_ticket','boot_time','boot_stops')}
            witness.update(boot_sent=consent['boot_sent'])
        if 'boot_key' in consent and r.get('stage')=='guard':
            self.scan_due=self.next_try=0
            return self.publish(g,'rescan',self.sample(g))
        if r['rc']:
            # An existing link cannot validate a key edit. Only a
            # transition to a different WPA target can be reconciled.
            if not change or not pmk:
                return self.fail(g,'join_failed',self.sample(g),auto)
            uncertain=True
        plan.boot,plan.radio_at=initial_boot,radio_at
        plan.witness,plan.uncertain=witness,uncertain
        return True

    def await_port(self,g,s,plan):
        try:
            return self.observe_port(g,s,plan)
        finally:
            self.binding_until=None

    def observe_port(self,g,s,plan):
        net,auto,strict=plan.net,plan.auto,plan.strict
        ticket,consent,prior=plan.ticket,plan.consent,plan.prior
        uncertain,change,start=plan.uncertain,plan.change,plan.start
        supplied=bool(plan.pmk and not plan.saved)
        initial_faults=s.get("fw_faults")
        deadline=self.clock()+16
        if plan.witness or plan.stopped:
            deadline=min(deadline,plan.radio_at+TICKET_LIFETIME)
            self.binding_until=deadline
        replies=ports=0
        pair=observed=None
        expired=s.get('mgt_expired')
        stage=None
        while self.clock()<=deadline:
            s=self.sample(g)
            if self.clock()>deadline or not plan.continuous(s,self.boot):
                if s.get('net')==net:
                    self.record(g,s,move=dict(spent=True))
                return self.publish(g,'client_unknown',s)
            if plan.stopped:
                if (not self.drop_receipt or self.boot!=plan.boot
                        or self.drop_receipt[1][0]!='next' or self.guard_error
                        or self.start_target and not self.start_target()
                        or auto and not plan.pmk and not self.permit_open(net)
                        or s.get('fw_faults',initial_faults)!=initial_faults):
                    return self.publish(g,'client_unknown',s)
                if s.get('epoch')==prior[0]+1 and s.get('started_ns'):
                    generation_pair=[s['epoch'],s['started_ns']]
                    if plan.observed and plan.observed!=generation_pair:
                        return self.publish(g,'client_unknown',s)
                    plan.observed=generation_pair
                elif plan.observed and s.get('epoch') is not None:
                    return self.publish(g,'client_unknown',s)
                if (s.get('drop_wait') and not (s.get('parked') and s.get('mlme')==1)
                        or not s.get('present')):
                    replies=ports=0
                    if self.clock()>=deadline:
                        break
                    self.sleep(g,min(.15,deadline-self.clock()))
                    continue
                if s.get('net')==net and not s.get('own_drop'):
                    return self.publish(g,'client_unknown',s)
            if strict and read_gap(s):
                replies=ports=0
                if self.clock()>=deadline:
                    break
                if self.start_target and not self.start_target():
                    return self.publish(g,'rescan',s)
                self.log('handover',op=g,phase='read_gap',ms=int(1000*(self.clock()-start)))
                self.sleep(g,min(.2,max(0,deadline-self.clock())))
                continue
            current=(s.get('mlme'),s.get('mgt_expired'),s.get('mgt_resent'))
            if strict and current!=stage:
                self.log('join_stage',state=s,op=g,phase='association',ms=int(1000*(self.clock()-start)))
                stage=current
            pair=[s.get('epoch'),s.get('started_ns')]
            if strict and (s.get('fw_dead') or s.get('fw_hold') or
                    s.get('fw_faults',initial_faults)!=initial_faults):
                return self.fail(g,'lost',s,auto)
            if strict and pair!=observed:
                observed=pair
                replies=ports=0
            # A parked SCAN has exhausted its target and owns no wire
            # request. Never infer this from a timer or an empty AP list.
            if (strict and s.get('parked') and s.get('mlme')==1 and
                    s.get('present') and not s.get('published') and not s.get('net')
                    and not uncertain and (change or supplied)):
                if expired is not None and (s.get('mgt_expired',expired)-expired)%2**32>=2:
                    s=dict(s,assoc_exhausted=True)
                return self.fail(g,'join_failed',s,auto)
            moved=not strict or (not change and not supplied) or pair!=prior
            if (moved and s['present'] and s['net']==net and s.get('port_valid',True) is True
                    and (not uncertain or s.get('abi') is True)):
                ports=ports+1 if (s.get('port_valid') is True and s.get('abi') is True
                    and s.get('started_ns') and not s.get('managed') and not s.get('leaving')
                    and not s.get('checking_radio') and not (s.get('survey') or {}).get('disabled')) else 0
                replies+=1
                if replies>=2:
                    break
            else:
                replies=ports=0
                if s['present'] and s['net'] and s['net']!=net:
                    # A submitted command may still produce the requested
                    # RUN. Wait without a second WPA or a DHCP on stale data.
                    if not ticket or pair!=prior or s['net']!=consent['drained_from']:
                        return self.fail(g,'mismatch',s,auto)
            if plan.witness and ports:
                plan.observed=pair
            if strict and ports==1:
                continue  # re-read the port immediately in a separate helper
            fast=strict and 'mlme' in s and self.clock()-start<2
            self.sleep(g,0.08 if fast else 0.2 if strict else 0.65)
        if replies<2:
            if strict and not uncertain and read_gap(s):
                return self.publish(g,'unavailable',s)
            if ticket and s.get('net')==consent['drained_from'] and pair==prior:
                return self.restore_source(g,s)
            return self.fail(g,'join_failed' if uncertain else 'auth_timeout',s,auto)
        self.log('associated',op=g,state=s,ms=int((self.clock()-start)*1000))
        plan.ports,plan.observed,plan.initial_faults=ports,observed,initial_faults
        return s

    def commit_profile(self,g,s,plan):
        net,auto,pmk=plan.net,plan.auto,plan.pmk
        saved,owner,remember=plan.saved,plan.owner,plan.remember
        strict,ports,uncertain=plan.strict,plan.ports,plan.uncertain
        observed,prior=plan.observed,plan.prior
        # Port authorization and lease confirmation are independent.
        # Only commit a new key after two coherent native WPA samples
        # from a different RUN following an acknowledged command.
        # A password supplied now is not proof of any stored credential.
        # Promote it only after committing and reading back the selected owner.
        self.witnessed_entry=bool(strict and ports>=2 and not uncertain and
                                  observed!=prior and not auto and pmk)
        self.temporary_entry=bool(pmk and not saved)
        committed=save_error=False
        if (self.witnessed_entry and remember and not saved):
            self.guard(g)
            try:
                remember=False  # never retry a partial write on a later ACK
                self.save_key(g,owner,pmk)
                if hasattr(self,'session_stamp'):
                    self.start_target=self.start_check(g,net,owner,pmk,False)
                    if not self.start_target():
                        return self.publish(g,'rescan',s)
                self.temporary_entry=False
                committed=True
            except (OSError,ValueError):
                save_error=True
                self.log('save_failed',op=g)
        self.publish(g,'addressing',s)
        if self.start_target and not self.start_target():
            return self.publish(g,'rescan',s)
        plan.committed,plan.save_error,plan.remember=committed,save_error,remember
        return True

    def acquire_address(self,g,s,plan):
        from priv import drained
        ticket,uncertain,consent=plan.ticket,plan.uncertain,plan.consent
        net,owner,pmk,saved=plan.net,plan.owner,plan.pmk,plan.saved
        ports,observed,prior=plan.ports,plan.observed,plan.prior
        witness,auto,committed,strict=plan.witness,plan.auto,plan.committed,plan.strict
        sent=False
        if plan.stopped and (not self.drop_receipt or ports<2 or not s.get('own_drop')
                or self.boot!=plan.boot or self.clock()>plan.radio_at+TICKET_LIFETIME
                or self.drop_receipt[0]!=(g,self.boot,getattr(self,'revision',None))
                or self.start_target and not self.start_target()
                or auto and not pmk and not self.permit_open(net)):
            return self.publish(g,'client_unknown',s)
        reconciled=bool(ticket and uncertain and ports>=2 and observed!=prior and
                        self.move_target(net,owner,pmk,saved) and drained(s,net,observed))
        if strict and s.get('unconfirmed') and (not uncertain or reconciled) and not s.get('managed'):
            vacant=('drained_from' in consent or drained(s,net,observed))
            if ('held_source' in consent or 'transfer_token' in consent) and not vacant:
                return self.publish(g,'client_unknown',s)
            if (saved or committed) and not uncertain and ports>=2 and observed!=prior and owner!=net and (vacant or witness):
                self.authorized(s,owner,pmk,starting=True)
            if witness and not vacant:
                try:
                    bound=self.bind_client(g,s,plan)
                finally:
                    self.binding_until=None
                if not bound:
                    return
                r,s=bound
            else:
                r=self.restart(g,s,vacant=vacant)
            sent=True
            if r['rc']:
                self.log('dhcp_error',op=g,rc=r['rc'],state=s,stage=r.get('stage'))
            s=self.sample(g)
            if r['rc'] and r.get('stage') in ('guard','drain'):
                return self.fail(g,'client_unknown' if witness else 'conflict',s,auto)
        return s,sent

    def bind_client(self,g,s,plan):
        net,auto,pmk=plan.net,plan.auto,plan.pmk
        witness,pre_client,initial_boot=plan.witness,plan.pre_client,plan.boot
        ports,observed,radio_at=plan.ports,plan.observed,plan.radio_at
        end,grace=plan.end,plan.grace
        from priv import client_key,waiting_for_dad
        if ports<2 or observed[0]!=1 or not self.boot or self.boot=='000000000000':
            return self.publish(g,'client_unknown',s)
        self.record(g,s,move=dict(spent=True))
        # No mutation in this loop. In particular a failed observation
        # is not an instruction to start a second DHCP client.
        expires=radio_at+TICKET_LIFETIME
        stop=min(end,self.clock()+BIND_WAIT,expires)
        ordinary_stop=self.binding_until=stop
        def log_bind(rc,state,**extra):
            now=self.clock()
            self.log('handover',op=g,state=state,phase='boot_bind',rc=rc,
                     wpa_ms=max(0,int(1000*(now-radio_at))),
                     ticket_left_ms=max(0,int(1000*(expires-now))),**extra)
        def authorized_now():
            return (self.valid(g) and self.boot==initial_boot and self.clock()<=stop
                    and (not self.start_target or self.start_target())
                    and (not auto or pmk or self.permit_open(net)))
        log_bind(17,s)
        waiting_exit=None
        while True:
            if not s.get('net') and s.get('present'):
                # The proof covers only retiring the old, still attached
                # client after AP loss. No use for BOUND, START or repair.
                from priv import unaddressed
                if (waiting_exit and self.valid(g) and self.boot==initial_boot and self.clock()<=stop
                        and self.prefs['enabled'] and self.revision==self.auto_revision
                        and not self.policy_busy() and not self.pending and not s.get('managed')
                        and not s.get('client_unsafe') and s.get('port_valid') is False
                        and s.get('config')=='dhcp' and unaddressed(s)
                        and s.get('client_attached',True) is True and s.get('rcs',{}).get('dhcp')==0
                        and [s.get('epoch'),s.get('started_ns')]==observed
                        and s.get('agent_id')==pre_client[0] and s.get('primary')==pre_client[1]):
                    receipt,observation=waiting_exit
                    receipt(observation)
                return self.fail(g,'lost',s,auto)
            if not plan.continuous(s,self.boot):
                return self.publish(g,'client_unknown',s)
            if read_gap(s):
                if not authorized_now() or self.clock()>=stop:
                    return self.publish(g,'unavailable',s)
                self.sleep(g,min(.25,stop-self.clock()))
                s=self.sample(g)
                continue
            if [s.get('epoch'),s.get('started_ns')]!=observed:
                return self.publish(g,'client_unknown',s)
            if self.clock()>stop:
                return self.publish(g,'client_busy',s)
            if s.get('net')!=net:
                return self.fail(g,'lost',s,auto)
            if not authorized_now():
                return self.publish(g,'rescan',s)
            if (plan.rejected_ack and s.get('ack_id')==plan.rejected_ack and response_evidence(s)):
                return self.publish(g,'client_unknown',s)
            accepted=self.client_receipt(s,dict(spent=True))
            def commit(reply):
                if authorized_now():
                    accepted(reply)
                    if (getattr(self,'direct_scope',None) and reply.get('boot_bound')
                            and reply.get('client_stamp') and self.witnessed_entry):
                        self.direct_client=(self.radio_key(s),reply['client_stamp'])
                    if hasattr(self,'forget_first') and (self.pending_lease or {}).get('client'):
                        self.forget_first()
            r=self.op(g,'fresh',net=net,generation=observed,binding=client_key(s),
                      _receipt=commit,boot_counts=plan.floor,**witness)
            if not authorized_now():
                log_bind(r['rc'],s,reason='timeout' if self.clock()>stop else 'revoke')
                return self.publish(g,'client_busy' if self.clock()>stop else 'rescan',s)
            if r['rc']!=17 or r.get('stage')!='guard':
                break
            waiting_exit=((accepted,r) if r.get('departure') and r.get('client_stamp') else None)
            counts=r.get('counts')
            if counts is not None:
                if (not isinstance(counts,list) or len(counts)!=3 or
                        any(type(n) is not int or not old<=n<2**32 for n,old in zip(counts,plan.floor))):
                    return self.publish(g,'client_unknown',s)
                plan.floor=counts
            # A completed WAIT for kernel DAD can use the remainder of
            # the original ticket. A slow call, missing read or untrusted
            # carrier alone cannot extend the observation. No new WPA.
            if (stop<expires and r.get('dad_pending') is True and net[2]=='wpa'
                    and waiting_for_dad(s) and plan.floor[1:]==[s['dhcp_recv'],0]):
                # The agent may count a reply before its tentative address
                # is usable. Waiting neither proves ACK nor permits DROP.
                stop=self.binding_until=expires
                log_bind(17,s,dad_pending=True)
            remaining=stop-self.clock()
            if remaining<=0:
                log_bind(17,s,reason='timeout')
                return self.publish(g,'client_busy',s)
            self.sleep(g,min(.25 if self.clock()<grace else .5,remaining))
            s=self.sample(g)
        self.binding_until=None
        # Normal joins retain their original address budget. Only a
        # completed late bind can consume the rest of the original window.
        if not r['rc'] and self.clock()>ordinary_stop and stop==expires:
            plan.end=expires
        log_bind(r['rc'],s)
        return r,s

    def await_address(self,g,plan,s,sent):
        net,auto,pmk,strict=plan.net,plan.auto,plan.pmk,plan.strict
        witness=plan.witness
        initial_boot=plan.boot if witness else None
        grace,end,start=plan.grace,plan.end,plan.start
        saved,owner,remember=plan.saved,plan.owner,plan.remember
        prior,observed,initial_faults=plan.prior,plan.observed,plan.initial_faults
        uncertain,committed,save_error,ports=plan.uncertain,plan.committed,plan.save_error,plan.ports
        while True:
            if strict and read_gap(s):
                if self.clock()>=end:
                    return self.publish(g,'unavailable',s)
                self.sleep(g,min(.25,end-self.clock()))
                s=self.sample(g)
                continue
            if (witness and s.get('net')==net and (self.boot!=initial_boot or
                    (self.start_target and not self.start_target()) or
                    auto and not pmk and not self.permit_open(net))):
                return self.publish(g,'rescan',dict(s,unconfirmed=True))
            if (witness and self.clock()>=grace and self.clock()<end and s.get('unconfirmed') and
                    (self.pending_lease or {}).get('boot_bound') and hasattr(self,'repair_boot')):
                from priv import boot_waiting
                if boot_waiting(s) and (s['lease']=='BOUND' or self.clock()>=grace+8):
                    witness=None
                    self.repair_boot(g,s,deadline=end)
                    s=self.sample(g)
            if strict and (s.get('fw_dead') or s.get('fw_hold') or
                    s.get('fw_faults',initial_faults)!=initial_faults or [s.get('epoch'),s.get('started_ns')]!=observed):
                return self.fail(g,'lost',s,auto)
            if not s['present'] or s['net']!=net or (uncertain and s.get('abi') is not True):
                return self.fail(g,'lost',s,auto)
            if s['managed'] or s['config'] not in ('missing','dhcp'):
                return self.fail(g,'conflict',s,auto)
            if usable(s) and not s['tentative']:
                self.guard(g)
                self.retry=0
                self.blocked=False
                self.next_auto=0
                try:
                    if save_error:
                        return self.publish(g,'unsaved',s)
                    if remember and pmk and not uncertain and ('port_valid' not in s or ports>=2):
                        self.save_key(g,owner,pmk)
                    elif (saved or committed) and not uncertain:
                        if saved:
                            self.profiles.select(owner)
                        if strict and ports>=2 and observed!=prior and s.get('ack_id'):
                            self.authorized(s,owner,pmk)
                except (OSError,ValueError):
                    self.log('save_failed',op=g)
                    return self.publish(g,'unsaved',s)
                self.log('ready',op=g,state=s,ms=int((self.clock()-start)*1000))
                return self.publish(g,'ready',s,key_unsaved=bool(uncertain and remember and plan.pmk and not saved))
            if (strict and self.clock()>=grace and s.get('unconfirmed') and
                    hasattr(self,'local_path') and not self.profiles.manual() and
                    ((self.pending_lease or {}).get('client') or {}).get('origin')):
                from priv import missing_route
                if missing_route(s):
                    # Keep observing this RUN on ordinary polls. Do not spend
                    # the DHCP timeout and late-ACK hold waiting for a route.
                    self.late=(net,save_error,self.clock()+60)
                    self.late_run=observed
                    self.local_path(g,s)
                    return self.publish(g,'addressing',s)
            if self.clock()>=end:
                self.guard(g)
                # A manual join can start while manual-off is still durable.
                # Only its own confirmed result may lift that earlier pause.
                self.late_from_pause=not auto and self.profiles.manual()
                self.late_pause_revision=getattr(self,'manual_revision',None)
                self.late_run=observed if strict else None
                self.late=(net,bool(remember and plan.pmk and not saved),self.clock()+60)
                return self.fail(g,'dhcp_timeout',s,auto)
            # Never repeat a mutation on an ambiguous helper result.
            if not strict and not uncertain and not sent and not s['tentative'] and (self.clock()>=grace or s['lease'] not in PENDING):
                self.legacy_address(g,s)
                sent=True
            # Keep responsive through the offer window and DAD. No extra
            # DHCP commands and no short deadline on a slow server.
            active=strict and 'mlme' in s and self.clock()-start<9
            self.sleep(g,0.2 if active else (0.25 if self.clock()<grace else 0.75) if strict else 1)
            s=self.sample(g)

    def lease_guard(self,s):
        from priv import client_key
        proof=self.pending_lease or {}
        if (not proof.get('confirmed') or not s.get('ack_id') or not usable(s)
                or not same_run(proof,s,self.boot)):
            return {}
        c=proof.get('client')
        return dict(lease_proof=client_key(s),lease_stamp=c['stamp'] if c else None)

    def renew(self,g,old):
        if not old.get('present') or read_gap(old):
            return self.publish(g,'unavailable',old)
        if not old.get('net'):
            return self.publish(g,'lost',old)
        strict='epoch' in old
        retained=usable(old) and not old.get('tentative')
        first=strict and old.get('unconfirmed') and not old.get('ack_id')
        self.log('before_dhcp',op=g,state=old)
        if strict and old.get('unconfirmed'):
            if (self.pending_lease or {}).get('move'):
                from priv import drained,generation
                current=old
                if not drained(old,old['net'],generation(old)):
                    result=self.retire(g,old,lambda:True)
                    if result is None:
                        self.log('renew_result',op=g,phase='renew_failed',rc=16,state=old)
                        return
                    current,_=result
                r=self.restart(g,current,vacant=True)
            elif old.get('port_valid') and old.get('rcs',{}).get('dhcp')!=2:
                self.log('renew_result',op=g,phase='client_unknown',rc=16,state=old)
                return self.publish(g,'client_unknown',old)
            else:
                r=self.restart(g,old,vacant=bool(old.get('port_valid')))
        else:
            scope=self.lease_guard(old) if strict else {}
            rev=getattr(self,'revision',0)
            self.retiring=lambda:(not self.pending and getattr(self,'revision',0)==rev)
            try:
                r=self.extend_address(g,old,**scope)
            finally:
                self.retiring=None
        if r['rc']:
            self.log('dhcp_error',op=g,rc=r['rc'],state=old)
        else:
            self.publish(g,'renew_requested',old)
        end=self.clock()+12
        pre=False
        while True:
            s=self.sample(g)
            # A failed observation is not a confirmed disassociation.
            if read_gap(s):
                pre=False
                if self.clock()>=end:
                    phase='renew_failed'
                    break
                self.sleep(g,1)
                continue
            if s['net']!=old['net'] or ('epoch' in old and
                    (s.get('epoch'),s.get('started_ns'))!=(old['epoch'],old['started_ns'])):
                phase='lost'
                break
            if s.get('managed') or s.get('config') not in ('missing','dhcp'):
                phase='conflict'
                break
            pre=s['lease']=='PRE_BOUND' or (pre and s['lease']=='BOUND')
            k='ack_id' if strict else 'lease_id'
            # PRE_BOUND can be missed between two helper polls. In the
            # generation-aware path require a proven ACK in this RUN.
            new=(first and not r['rc'] and s.get(k) and proven(self.pending_lease,s,self.boot))
            changed=old.get(k) and s.get(k) and old[k]!=s[k]
            # A pre-dispatch refusal cannot own a concurrent ACK. A
            # dispatched EXTEND can time out before the lease changes
            # (TL03). Reconcile only an already proven lease in this RUN.
            delayed=(r['rc']==124 and r.get('stage')!='guard' and retained and changed)
            if r['rc'] and changed and not delayed:
                phase='renew_failed'
                break
            if ((not r['rc'] or delayed) and usable(s) and s['lease']=='BOUND' and not s.get('tentative')
                    and not s.get('leaving') and (new or changed or (not strict and pre))):
                phase='renewed'
                break
            if self.clock()>=end:
                phase=('lease_retained' if retained and usable(s) and not s.get('tentative')
                       and not s.get('leaving') and old.get(k)==s.get(k) else 'renew_failed')
                break
            self.sleep(g,1)
        self.log('renew_result',op=g,phase=phase,rc=r['rc'],state=s)
        return self.publish(g,phase,s)

    def clear_late(self):
        self.late=None
        self.late_notice=None
        self.late_run=None
        self.late_from_pause=False
        self.late_pause_revision=None

    def finish_late(self,g,s):
        # Only use a fresh sample, which has already checked RUN, boot,
        # takeover and address proof. Survey results grant no authority.
        notice=self.late or self.late_notice
        if not notice:
            return False
        if ((self.late_from_pause and (not self.late or self.clock()>=self.late[2] or
                self.late_pause_revision is not None and
                self.late_pause_revision!=self.pause_revision()))
                or (not self.late_from_pause and self.profiles.manual())):
            self.clear_late()
            return False
        net,unsaved=notice[:2]
        if (s.get('abi') is not True or (s.get('survey') or {}).get('disabled')
                or s.get('net')!=net or not usable(s)
                or s['managed'] or s['tentative'] or
                (self.late_run and self.late_run!=[s.get('epoch'),s.get('started_ns')])):
            return False
        profiles=self.profiles.all()
        self.guard(g)
        if self.late_from_pause:
            self.profiles.manual(False)
        self.clear_late()
        self.retry=0
        self.blocked=False
        self.next_auto=0
        self.log('ready',op=g,state=s)
        self.publish(g,'ready',s,profiles=profiles,key_unsaved=unsaved)
        return True

    def waiting(self,g,s):
        # Subclasses may observe the radio but must not mutate the lease.
        pass

    def work(self,g,kind,args):
        self.guard(g)
        if kind in ('join','leave','forget'):
            self.clear_late()
        if self.guard_error and kind not in ('poll','check'):
            if kind=='leave':
                self.profiles.manual(True)
            return self.publish(g,'unavailable',self.sample(g))
        if kind=='leave':
            self.profiles.manual(True)
            self.blocked=True
            r=self.op(g,'leave',**self.lease_guard(self.sample(g)))
            s=self.sample(g)
            return self.publish(g,'off' if not r['rc'] and s['present'] and not s['net'] else 'leave_failed',s)
        if kind=='forget':
            self.profiles.forget(*args)
            self.blocked=True
        if kind=='scan':
            r=self.op(g,'scan')
            return self.publish(g,'scanned' if not r['rc'] else 'scan_failed',
                                self.sample(g),aps=r.get('aps',[]))
        s=self.sample(g)
        if kind=='check':
            return self.publish(g,'checked',s,checks=access(s))
        if kind=='join':
            self.retry=0
            self.blocked=False
            return self.connect(g,s,*args)
        if kind=='renew':
            return self.renew(g,s)
        if kind=='poll':
            if s['present']:
                if self.outage_since is not None:
                    self.log('recovered',op=g,state=s)
                self.outage_since=None
                self.warned=False
            elif self.outage_since is None:
                self.outage_since=self.clock()
                self.log('gap',op=g,state=s)
            elif not self.warned and self.clock()-self.outage_since>=60:
                self.warned=True
                self.log('failure',phase='unavailable',op=g,state=s)
                return self.publish(g,'unavailable',s)
            if self.finish_late(g,s):
                return
            if self.late:
                if (not self.late_from_pause and s.get('unconfirmed') and s.get('net')
                        and hasattr(self,'local_path') and not self.guard_error):
                    from priv import missing_route
                    if missing_route(s) and self.local_path(g,s):
                        return
                self.publish(g,'status',s,profiles=self.profiles.all())
                return self.waiting(g,s)
        if usable(s):
            if not self.profiles.manual():
                self.retry=0
                self.blocked=False
                self.next_auto=0
        self.publish(g,'status',s,profiles=self.profiles.all())
        return self.idle(g,s)

    def idle(self,g,s):
        # Original RC3 client policy. The desktop manager overrides this
        # hook and only authorizes WPA from a fresh scan.
        if self.blocked or self.profiles.manual() or self.clock()<self.next_auto or usable(s):
            return
        if not s['present'] or s['managed'] or s['config'] not in ('dhcp','missing'):
            return
        profiles=self.profiles.all()
        last=self.profiles.last()
        net=profiles.get(last)
        if net and (not s['net'] or s['net']==net):
            self.log('before_auto',op=g,state=s)
            self.connect(g,s,net,auto=True)

    def save_key(self,g,owner,pmk):
        self.profiles.save(owner,pmk)

    def prepare_work(self):
        pass

    def completed_work(self):
        pass

    def worker(self):
        while True:
            with self.cv:
                self.prepare_work()
                if self.closed:
                    return
                if self.pending is None:
                    self.seq+=1
                g=self.seq
                self.active=self.pending or ('poll',())
                self.pending=None
                kind,args=self.active
            try:
                self.work(g,kind,args)
            except Cancelled:
                self.log('cancelled',op=g)
            except Exception as e:
                self.log('failure',op=g,exc=type(e).__name__)
                self.blocked=True
                if self.valid(g):
                    self.notify(g,'failed',{}, {})
            finally:
                with self.cv:
                    self.active=None
                    self.completed_work()
                    args=None
                    self.cv.wait_for(lambda:self.closed or self.pending is not None,timeout=self.period)
