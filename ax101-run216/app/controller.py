"""One worker owns every sample and mutation. GTK only enqueues intents."""
import json
import threading
import time
from axio import HELPER, command, target, usable, PENDING, access
from storage import derive

def invoke(action, **data):
    rc,out=command(['/usr/bin/pfexec',HELPER,action],32,json.dumps(data).encode())
    if rc:
        return {'rc':rc}
    try:
        return json.loads(out)
    except ValueError:
        return {'rc':125}

class Cancelled(Exception):
    pass

class Controller:
    def __init__(self,profiles,notify,log,call=invoke,clock=time.monotonic,pause=None):
        self.profiles,self.notify,self.log=profiles,notify,log
        self.call,self.clock,self.pause=call,clock,pause
        self.cv=threading.Condition()
        self.pending=None
        self.active=None
        self.seq=0
        self.closed=False
        self.retry=0
        self.next_auto=0
        # A stale lease must stay unconfirmed across retries, cancellation
        # and the next idle poll, not just during one call to _join.
        self.pending_lease=None
        self.saw_prebound=False
        self.last_idle=None
        self.idle_at=0
        self.blocked=False
        self.joining=False
        self.thread=threading.Thread(target=self.worker,name='ax101-serial',daemon=False)

    def submit(self,kind,*args):
        with self.cv:
            req=(kind,args)
            if self.closed or req==self.pending or (req==self.active and not self.pending):
                return
            if kind in ('scan','check') and (self.joining or self.pending or (self.active and self.active[0]!='poll')):
                return
            self.seq+=1
            self.pending=req
            self.cv.notify_all()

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

    def op(self,g,name,**data):
        self.guard(g)
        start=self.clock()
        r=self.call(name,**data)
        elapsed=int((self.clock()-start)*1000)
        if name!='status' or self.joining or r['rc'] or elapsed>=1000:
            self.log('call',op=g,action=name,rc=r['rc'],ms=elapsed)
        self.guard(g)
        return r

    def sample(self,g):
        r=self.op(g,'status')
        s=r.get('state',{'present':False,'net':None})
        if self.pending_lease and s['present'] and s['net']==self.pending_lease[0]:
            old=self.pending_lease[1]
            if s['lease']=='PRE_BOUND':
                self.saw_prebound=True
            changed=bool(old and s['lease_id'] and s['lease_id']!=old)
            if usable(s) and s['lease']=='BOUND' and (changed or self.saw_prebound):
                self.pending_lease=None
            else:
                s=dict(s,unconfirmed=True)
        if self.joining or s!=self.last_idle or self.clock()-self.idle_at>=60 or r['rc']:
            self.log('sample',op=g,state=s,rc=r['rc'])
            if not self.joining:
                self.last_idle=s
                self.idle_at=self.clock()
        return s

    def publish(self,g,key,s,**extra):
        self.guard(g)
        self.notify(g,key,s,extra)

    def fail(self,g,key,s,auto):
        self.log('failure',op=g,phase=key,state=s)
        if auto:
            self.retry+=1
            # An unanswered join cannot distinguish a bad key from AP loss.
            # Limit automatic attempts. A later manual selection starts a new epoch.
            if self.retry<3:
                self.next_auto=self.clock()+(4,12)[self.retry-1]
                self.publish(g,'backoff',s)
                return
        self.blocked=True
        self.publish(g,key,s)

    def connect(self,g,s,net,password=None,remember=False,auto=False):
        self.joining=True
        try:
            return self._join(g,s,net,password,remember,auto)
        finally:
            self.joining=False

    def _join(self,g,s,net,password,remember,auto):
        net=target(*net)
        start=self.clock()
        if not s['present'] or s['managed'] or s['config'] not in ('missing','dhcp'):
            return self.fail(g,'unavailable',s,auto)
        if auto and s['net'] and s['net']!=net:
            return self.publish(g,'preserved',s)
        saved=password is None and net[2]=='wpa'
        pmk=None
        if net[2]=='wpa':
            pmk=self.profiles.get(net) if saved else derive(net,password)
        change=s['net']!=net
        if change and s['ip']:
            self.pending_lease=(net,s['lease_id'])
            self.saw_prebound=False
        if change or password is not None:
            # Even on the same AP, an explicit key edit must go through the
            # stop, WPA and port-valid path before replacing a stored key.
            self.log('before_join',op=g,state=s)
            self.publish(g,'joining',s)
            r=self.op(g,'wpa' if pmk else 'open',net=net,pmk=pmk,auto=auto)
            if r['rc']:
                return self.fail(g,'join_failed',self.sample(g),auto)
        deadline=self.clock()+16
        replies=0
        while self.clock()<deadline:
            s=self.sample(g)
            if s['present'] and s['net']==net:
                replies+=1
                if replies>=2:
                    break
            else:
                replies=0
                if s['net']:
                    return self.fail(g,'mismatch',s,auto)
            self.sleep(g,0.65)
        if replies<2:
            return self.fail(g,'auth_timeout',s,auto)
        self.publish(g,'addressing',s)
        end=self.clock()+24
        grace=self.clock()+4
        sent=False
        while True:
            if not s['present'] or s['net']!=net:
                return self.fail(g,'lost',s,auto)
            if s['managed'] or s['config'] not in ('missing','dhcp'):
                return self.fail(g,'conflict',s,auto)
            if usable(s):
                self.guard(g)
                self.retry=0
                self.blocked=False
                self.pending_lease=None
                self.next_auto=0
                try:
                    if remember and pmk:
                        self.profiles.save(net,pmk)
                    elif saved:
                        self.profiles.select(net)
                except (OSError,ValueError):
                    self.log('save_failed',op=g)
                    return self.publish(g,'unsaved',s)
                self.log('ready',op=g,state=s,ms=int((self.clock()-start)*1000))
                return self.publish(g,'ready',s)
            if self.clock()>=end:
                return self.fail(g,'dhcp_timeout',s,auto)
            if not sent and not s['tentative'] and (self.clock()>=grace or s['lease'] not in PENDING):
                self.log('before_dhcp',op=g,state=s)
                r=self.op(g,'renew' if s.get('unconfirmed') or s['lease'] in PENDING else 'dhcp',net=net)
                sent=True
                # DHCP_EXTEND with zero wait can acknowledge the request
                # before the lease changes. Only sample() can confirm it.
                if r['rc']:
                    self.log('dhcp_error',op=g,rc=r['rc'],state=s)
            self.sleep(g,1)
            s=self.sample(g)

    def work(self,g,kind,args):
        if kind=='leave':
            self.profiles.manual(True)
            self.blocked=True
            r=self.op(g,'leave')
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
            self.profiles.manual(False)
            self.retry=0
            self.blocked=False
            return self.connect(g,s,*args)
        if kind=='renew':
            if not s['net']:
                return self.publish(g,'lost',s)
            r=self.op(g,'renew',net=s['net'])
            now=self.sample(g)
            phase='renew_failed'
            if not r['rc'] and now['net']==s['net']:
                phase='renew_requested'
                if (usable(now) and now['lease']=='BOUND' and now['lease_id']
                        and now['lease_id']!=s['lease_id']):
                    phase='renewed'
            return self.publish(g,phase,now)
        if usable(s):
            if not self.profiles.manual():
                self.retry=0
                self.blocked=False
            self.pending_lease=None
        self.publish(g,'status',s,profiles=self.profiles.all())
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

    def worker(self):
        while True:
            with self.cv:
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
                    args=None
                    self.cv.wait_for(lambda:self.closed or self.pending is not None,timeout=4)
