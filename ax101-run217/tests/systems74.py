"""Additional TL74 controls. Isolated Linux only. OS and radio are synthetic.
Use the exact task fixtures against the selected application unchanged.
"""
import contextlib,errno,itertools,json,os,signal,sys,tempfile,types
from pathlib import Path
from unittest.mock import patch
task=Path(sys.argv.pop()).resolve()
sys.path.insert(0,str(task/'tests'))
from commands import Host,field,dispatch,live,A,B,C,D,reopen,priv,axio,controller,manager,row
from journey60 import survey
from replay import storage
assert __debug__ and sys.flags.isolated and os.geteuid()
def result(group,variant,ops):
    print(json.dumps(dict(group=group,case=variant,steps=ops,ok=True),sort_keys=True),flush=True)
def stable(b,h,dst):
    for i in range(6):
        if live(b,dst):break
        b.tick(2)
        dispatch(b,'poll')
    assert live(b,dst),(h.ops,b.events[-1][0])
    s=b.sample()
    assert s['ack_match'] and s['onlink'] and s['port_valid'] and s['route'] and s['dhcp_recv']>s['dhcp_bad']
    assert not any(k=='ready' and (not x['port_valid'] or not x['route'] or not x['ack_match']
                  or x.get('unconfirmed') or x['dhcp_recv']<=x['dhcp_bad']) for k,x,_ in b.events)

def profiles():
    for case,paused,kind in itertools.product(('new','old','empty'),(False,True),('saved','remember','once','change')):
        with field(A,'INIT_REBOOT') as b:
            h=Host(b,case)
            h.phase='' if case=='empty' else 'PRE_BOUND'
            b.p.manual(paused)
            before=b.p.get(A)
            if kind in ('remember','once'):b.p.forget(A)
            with h.wire():
                dispatch(b,'scan')
                dispatch(b,'join',A,*(() if kind=='saved' else ('lab-secret',kind!='once')))
                stable(b,h,A)
                assert not b.p.manual() and b.c.direct_scope is None and b.c.direct_client is None
                if kind=='once':assert A[1] not in b.p.all()
                elif kind=='change':assert b.p.get(A)!=before
                elif kind=='remember':assert b.p.get(A)
                else:assert b.p.get(A)==before
                need=['wpa']+(['cached','drop'] if case=='old' else [])+(['cache','start'] if case!='new' else [])+['ack']
                assert h.ops==need,(kind,h.ops)
                if kind=='saved':
                    dispatch(b,'join',A)
                    assert live(b,A) and h.ops==need,(h.ops,b.events[-1][0])
                for i in range(2):
                    b.tick(4)
                    dispatch(b,'poll')
                    assert h.ops==need
                result('profile',[case,paused,kind],h.ops)
def journey():
    for mode in ('paused','first','mate','paused-reopen'):
        with field(A,'INIT_REBOOT') as b:
            paused=mode.startswith('paused')
            b.p.manual(paused)
            if paused:
                b.c.close()
                b.c.thread.start()
                reopen(b,live=False)
                dispatch(b,'poll')
                for on in (False,True):dispatch(b,'preference','auto',on)
                assert b.p.manual() and b.c.prefs['auto'] and not b.steps
            if mode=='mate' or mode=='paused-reopen':
                if not paused:
                    b.c.close()
                    b.c.thread.start()
                reopen(b,live=False)
                dispatch(b,'sync')
            b.tick(65)
            b.boot_phase='PRE_BOUND'
            original=b.c
            if paused:
                dispatch(b,'scan')
                dispatch(b,'join',A)
            else:dispatch(b,'poll')
            assert live(b,A) and b.steps==['wpa','ACK'],(mode,b.steps,b.events[-1][0])
            assert not b.p.manual()
            dispatch(b,'resume')
            assert live(b,A) and b.steps==['wpa','ACK'],b.steps
            dispatch(b,'power_off')
            dispatch(b,'power_on')
            for _ in range(4):
                if live(b,A):break
                b.tick(3)
                dispatch(b,'poll')
            assert live(b,A),(mode,b.steps,b.events[-1][0])
            b.aps[:]=[row(C),row(A)]
            b.tick(3)
            dispatch(b,'scan')
            dispatch(b,'join',C)
            assert live(b,C) and b.c is original and 'renew' not in b.steps,(mode,b.steps)
            assert b.steps.count('radio_off')==b.steps.count('radio_on')==1
            result('journey',mode,b.steps)
def interrupted():
    for fault in ('sync','no_read','carrier','change','late','twice','new_choice','before_record','partial','read_error','marker','pause'):
        with field(A,'INIT_REBOOT') as b:
            h=Host(b,'old')
            h.phase='PRE_BOUND'
            original=h.act
            hits=[]
            def action(n,kw,cancel):
                r=original(n,kw,cancel)
                if n=='wpa' and not r['rc'] and not hits:
                    hits.append('wpa')
                    b.c.close()
                return r
            h.act=action
            with h.wire():
                dispatch(b,'poll')
            assert hits==['wpa'] and h.ops==['wpa'] and priv.pause_record()
            h.act=original
            reopen(b,live=False)
            b.tick(.05)
            if fault=='sync':
                with h.wire():dispatch(b,'sync')
                assert b.c.at_start and h.ops==['wpa']
            if fault=='no_read' or fault=='carrier':
                def transient(n,kw,cancel):
                    if n=='status' and len(hits)==1:
                        hits.append(fault)
                        if fault=='no_read':return dict(rc=16)
                        r=original(n,kw,cancel)
                        r['state']['carrier']=False
                        return r
                    return original(n,kw,cancel)
                h.act=transient
            if fault=='twice':
                def second(n,kw,cancel):
                    r=original(n,kw,cancel)
                    if n=='fresh' and r.get('stage')=='boot_bind' and len(hits)==1:
                        hits.append('bind')
                        b.c.close()
                    return r
                h.act=second
                with h.wire():dispatch(b,'poll')
                assert hits==['wpa','bind']
                h.act=original
                reopen(b,live=False)
            if fault=='change':h.n=B
            if fault=='late':b.tick(31)
            if fault=='pause':b.p.manual(True)
            if fault=='before_record':priv.pause_record([])
            if fault=='partial':priv.pause_record({'id':priv.pause_record()['id']})
            if fault=='read_error':
                with patch.object(priv,'pause_record',side_effect=OSError(errno.EIO,'fixture')) as denied:
                    with h.wire():dispatch(b,'poll')
                assert denied.called
            if fault=='marker':(b.p.new/'.initial-wpa').write_text('[')
            with h.wire():
                if fault=='new_choice':
                    h.next=C
                    dispatch(b,'join',C)
                    assert not b.c.at_start
                for _ in range(5):
                    dispatch(b,'poll')
                    b.tick(2)
                if fault in ('sync','no_read','carrier','twice'):
                    stable(b,h,A)
                    assert h.ops==['wpa','cached','drop','cache','start','ack'],(fault,h.ops)
                    if fault in ('no_read','carrier'):assert hits[-1]==fault
                else:
                    assert not live(b,A) and not set(h.ops)&{'drop','cache','start'},(fault,h.ops)
                    assert not (b.c.pending_lease or {}).get('client')
                result('resume',fault,h.ops)
def rapid():
    for initial in ('new','empty','old'):
        with field(A,'INIT_REBOOT') as b:
            h=Host(b,initial)
            h.phase='' if initial=='empty' else 'PRE_BOUND'
            with h.wire():
                dispatch(b,'poll')
                stable(b,h,A)
                for target in (C,A):
                    h.next=target
                    survey(b)
                    dispatch(b,'join',target)
                    stable(b,h,target)
                assert h.ops.count('ack')==h.ops.count('wpa')==3
                assert not set(h.ops)&{'renew','open','radio_off','radio_on'}
                result('rapid',initial,h.ops)
def interruption_points():
    for cut in ('drop','cache','start','ack','paused','revoked','renew'):
        with field(A,'INIT_REBOOT') as b:
            h=Host(b,'old')
            h.phase='PRE_BOUND'
            hits=[]
            step=h.event
            def inject():
                if hits:return
                if cut in ('paused','revoked','renew') and h.ops==['wpa']:
                    hits.append(cut)
                    if cut=='paused':b.p.manual(True)
                    if cut=='revoked':b.p.forget(A)
                    if cut=='renew':
                        old=b.c.seq
                        assert not b.c.submit('renew') and b.c.seq==old
                elif h.ops and h.ops[-1]==cut:
                    hits.append(cut)
                    b.c.close()
            def event():
                step()
                inject()
            run=h.run
            def command(*a,**kw):
                r=run(*a,**kw)
                inject()
                return r
            h.event=event
            h.run=command
            with h.wire(),patch.object(priv,'discard_cache',lambda:(h.ops.append('cache'),inject())):
                dispatch(b,'poll')
            assert hits==[cut],(cut,h.ops)
            before=list(h.ops)
            if cut not in ('paused','revoked','renew'):reopen(b,live=False)
            with h.wire():
                for _ in range(6):
                    b.tick(3)
                    dispatch(b,'poll')
                if cut=='renew':stable(b,h,A)
                if cut=='paused':assert b.p.manual()
                if cut in ('paused','revoked'):
                    assert not live(b,A) and 'drop' not in h.ops
                assert h.ops.count('start')<=1 and h.ops.count('drop')<=1 and h.ops.count('wpa')==1
                assert not set(h.ops[len(before):])&{'drop','cache','start','wpa','renew'},(cut,h.ops)
                result('cancel',cut,h.ops)
def new_agent():
    for fault in ('new','changed','unreadable','missing'):
        with field(A,'INIT_REBOOT') as b:
            h=Host(b,'empty')
            h.phase=''
            reads=[]
            def agent():
                if 'start' not in h.ops:return ''
                reads.append(len(reads))
                if fault=='missing' or fault=='unreadable' and len(reads)==2:return ''
                if fault=='changed' and len(reads)>1:h.scope='other'
                return h.scope
            with h.wire(),patch.object(priv,'agent_id',agent):
                dispatch(b,'poll')
                assert h.ops==['wpa','cache','start','ack'] and reads
                owned=bool((b.c.pending_lease or {}).get('client'))
                assert owned==(fault=='new'),(fault,owned,reads)
                if fault=='new':stable(b,h,A)
                if fault!='missing':assert len(reads)>=2
                result('spawn',fault,h.ops)

if __name__=='__main__':
    new_agent()
    interrupted()
    rapid()
    interruption_points()
    profiles()
    journey()
    print('SYSTEMS74=PASS')
