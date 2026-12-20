"""Private tmpfs + Linux user namespace ONLY. Real fd, owner, modes and lockf.
Synthetic client. Each call opens the control inode in a new interpreter.
"""
import json,os,signal,subprocess,sys,time
from pathlib import Path
from unittest.mock import patch
assert __debug__ and sys.flags.isolated and os.geteuid()==0 and Path('/lab').is_dir()
sys.path.insert(0,'/app')
import priv
def block(event,args):
    if event.startswith('socket.'):raise AssertionError(event)
sys.addaudithook(block)
path='/tmp/ax101-control.lock'
net=['test','02:00:00:00:00:01','wpa']
identity='1'*32
a=dict(present=True,abi=True,epoch=1,started_ns=101,stops=1,net=net,port_valid=True,
       primary=False,client_attached=True,agent_id='synthetic',lease='INIT_REBOOT',
       config='dhcp',rcs={'dhcp':0},dhcp_sent=4,dhcp_recv=0,dhcp_bad=0,
       carrier=True,interface_up=True,object_current='-----',object_persistent='U--')
def invoke(stage,killed=False):
    r=subprocess.run([sys.executable,'-IB',__file__,stage],timeout=30,stdout=subprocess.PIPE)
    assert r.returncode==(-signal.SIGKILL if killed else 0),(stage,r.returncode)
    return r.stdout
def die():
    os.kill(os.getpid(),signal.SIGKILL)
def exercise(stage):
    fd=os.open(path,os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR,0o600)
    assert os.fstat(fd).st_uid==0 and os.fstat(fd).st_mode&0o777==0o600
    if stage=='locked':
        try:priv.reserve(fd)
        except BlockingIOError:return
        raise AssertionError('other supervisor acquired a held lock')
    priv.reserve(fd)
    priv.worker_lock(fd)
    priv._control=fd
    if stage=='lock':
        invoke('locked')
        die()
    if stage=='pause':
        priv.park_drop(dict(a,own_drop=True),['ok'],dict(stop_boot='f'*12),None)
        assert len(priv.pause_record())==9
        return
    if stage=='retained':
        assert isinstance(priv.pause_record(),list) and len(priv.pause_record())==9
        return
    if stage=='blank':
        assert priv.pause_record() is None
        return
    if stage in ('before','partial','error','after','expired','fsync','oversize','cancel'):
        when=time.monotonic_ns()-(31_000_000_000 if stage=='expired' else 0)
        proof=priv.boot_ticket(dict(a,stops=0),net,4,when,True)
        slot=dict(id=identity,key=proof,at=when,stops=0,sent=4,counts=[4,0,0],port=None,done=None)
        if stage=='before':die()
        if stage in ('partial','error','fsync'):
            put=os.pwrite
            hits=[]
            def short(f,data,offset):
                hits.append(offset)
                if stage=='error':raise OSError(28,'fixture full')
                return put(f,data[:len(data)//2],offset)
            def sync(f):
                hits.append(f)
                raise OSError(5,'fixture sync')
            with (patch.object(os,'fsync',sync) if stage=='fsync' else patch.object(os,'pwrite',short)):
                priv.hold_observation(slot)
            assert hits and priv.pause_record() is None
            return
        priv.pause_record(slot)
        if stage=='oversize':
            assert os.pwrite(fd,b' '*513,34)==513
            return
        if stage=='after':die()
        if stage=='expired':return
    s=a.copy()
    if stage=='changed':s['agent_id']='changed'
    if stage=='carrier':s['carrier']=False
    if stage=='advance':
        s.update(lease='BOUND',ip=True,address='192.0.2.90',ack_id='fresh',dhcp_recv=1,
                 ack_match=True,onlink=True,route=True)
    data=dict(observation=identity,boot_ticket='resume',boot_counts=[4,s['dhcp_recv'],0],
              generation=priv.generation(s),binding=priv.client_key(s))
    with patch.object(priv,'snapshot',lambda run:s):
        r=priv.bind_boot(s,data,net,None,lambda:stage=='cancel')
    if stage=='carrier':
        assert r['rc']==17 and priv.pause_record()['port']==[1,101]
        return
    if stage in ('bind','again','advance','kill_bind'):
        assert r['rc']==0 and r['client_stamp'] and priv.pause_record()['done']
        if stage=='kill_bind':die()
        print(priv.digest([r['client_stamp'],priv.pause_record()['at']]))
        return
    assert stage in ('refuse','changed','cancel') and r['rc']==16 and 'client_stamp' not in r
if len(sys.argv)>1:
    exercise(sys.argv[1])
else:
    invoke('lock',True)
    for fault in ('before','partial','error','fsync','oversize','expired','cancel'):
        invoke('pause')
        invoke('retained')
        invoke(fault,fault=='before')
        invoke('refuse')
        print('FD74',fault,'refused PASS')
    invoke('after',True)
    invoke('carrier')
    invoke('kill_bind',True)
    bound=invoke('again')
    assert bound and bound==invoke('bind')==invoke('advance')
    invoke('changed')
    invoke('refuse')
    invoke('after',True)
    invoke('pause')
    invoke('refuse')
    invoke('retained')
    print('LOCK74=PASS independent opens, serialization, SIGKILL, two record types, fixed expiry, client continuity')
