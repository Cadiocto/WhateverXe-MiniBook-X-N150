import sys,tempfile,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import controller,storage,manager,desktop,telemetry,axio

def ap(i,name=None,security='wpa'):
    return [name or ('Test %02d'%i),'02:08:00:00:%02x:%02x'%(i//256,i%256),security]

A=ap(1,'Домашняя сеть')
B=ap(2,'Studio')
C=ap(3,'Библиотека')
D=ap(4,'Guest', 'none')
E=ap(5,'Workshop')
def row(n,s='good',b=None):
    return dict(net=n,signal=s,band=b)
APS=[row(A,'excellent',2),row(B,'very good',5),row(C,'good'),row(D,'weak',2),row(E,'good',5)]
def state(n=None,good=False,**kw):
    d=dict(present=True,abi=True,net=n,running=bool(n),lease='BOUND' if good else 'PRE_BOUND',
        managed=False,config='dhcp',address='192.0.2.18' if good else '',ip=good,route=good,
        lease_id='new' if good else '',gateway='192.0.2.1',tentative=False,signal='excellent',
        freq=2437 if n else 0)
    d.update(kw)
    return d

class Sim:
    def __init__(self,home):
        self.home=Path(home)
        self.p=storage.Profiles(self.home)
        for n in (A,B,C):
            self.p.save(n,'1'*64)
        self.t=0
        self.actions=[]
        self.logs=[]
        self.events=[]
        self.aps=[dict(a) for a in APS]
        self.rejected=[]
        self.s=state()
        self.scan_rc=0
        self.wpa_rc=0
        self.leave_rc=0
        self.new()
    def new(self):
        self.c=manager.Manager(self.p,lambda g,k,s,e:self.events.append((k,s,e)),
            lambda k,**kw:self.logs.append((k,kw)),self.call,lambda:self.t,self.tick)
        self.c.smf_due=1e10
        return self.c
    def tick(self,n=4):
        self.t+=n
    def call(self,n,**kw):
        self.actions.append((self.t,n,kw.get('net')))
        if n=='status':
            return dict(rc=0,state=self.s)
        if n=='scan':
            return dict(rc=self.scan_rc,aps=self.aps)
        if n in ('wpa','open'):
            if kw['net'] not in self.rejected:
                self.s=state(kw['net'],True)
            return dict(rc=self.wpa_rc)
        if n=='leave':
            if not self.leave_rc:
                self.s=state()
            return dict(rc=self.leave_rc)
        return dict(rc=0)
    def run(self,kind='poll',*args):
        self.c.work(self.c.seq,kind,args)
    def ops(self,n):
        return [v for _,a,v in self.actions if a==n]
    def muts(self):
        return [a for _,a,_ in self.actions if a not in ('status','scan')]
