"""Current application Watch and serial worker. All network and RF inputs are synthetic."""
from pathlib import Path
import itertools,json,sys,traceback,threading
from unittest.mock import patch
if len(sys.argv)!=3 or not __debug__: raise SystemExit('usage: python3 -IB web.py HOLD_DIR APP_DIR')
sys.path.insert(0,str(Path(sys.argv.pop(1)).resolve()/'tests'))
from core import A,B,C,D,scene,manager,reach,label,dispatch
rows=[]
def evaluate(dst,keep,works,late):
    r=dict(group='WEB',id=f'WEB.{label(dst)}.keep{keep}.works{works}.late{late}')
    gate=threading.Event()
    started=threading.Event()
    if not late:gate.set()
    hits=[]
    def secure(s,host,ip):
        if host in reach.HOSTS:
            return 'internet' if host==reach.HOSTS[0] else 'unknown'
        hits.append(label(s['net']))
        return 'internet' if s['net']==C or works else 'unreachable'
    def arp(cmd,timeout):
        assert cmd[0]=='/usr/sbin/arp'
        return 0,'iwx0 '+b.s['gateway']+' 255.255.255.255 D 00:11:22:33:44:55'
    def probe(s):
        if s['net']==C and late:
            started.set()
            if not gate.wait(5):return dict(probe='unknown')
            # Deliberately late old positive even if cancelled. No real I/O.
            return dict(probe='internet',old_synthetic=True)
        return reach.check(s)
    def drain(b):
        for i in range(4):
            w=b.c.watch
            if w.busy:
                with w.out.not_empty:
                    if not w.out.not_empty.wait_for(lambda:bool(w.out.queue),timeout=3):
                        raise RuntimeError('probe stalled')
            dispatch(b,'poll')
            if not w.busy and w.last is not None:return
        raise RuntimeError('watch did not settle')
    try:
        with patch.object(reach.sys,'platform','sunos5'),patch.object(reach,'servers',return_value=['192.0.2.9']), \
             patch.object(reach,'route',return_value='iwx'),patch.object(reach,'resolve',return_value='8.8.8.8'), \
             patch.object(reach,'system',return_value='8.8.8.8'),patch.object(reach,'command',arp), \
             patch.object(reach,'packets',return_value={}),patch.object(reach,'secure',secure),scene(worker=True) as b:
            b.delay=.2
            w=b.c.watch
            w.probe=probe
            dispatch(b,'join',C)
            assert b.s['net']==C and manager.ready(b.sample()),'initial source'
            b.c.settings.set('external',True)
            dispatch(b,'poll')
            if late:
                if not started.wait(3):raise RuntimeError('old probe missing')
            else:
                drain(b)
                assert w.status=='internet','healthy source'
            n=len(b.events)
            b.reply_after=3
            b.lose(keep,dst,poll=False)
            b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False,client_attached=bool(keep))
            for _ in range(10):
                b.tick(2)
                dispatch(b,'poll')
                if b.s['net']==dst and manager.ready(b.sample()):break
            gate.set()
            assert b.s['net']==dst and manager.ready(b.sample()),'return failed'
            drain(b)
            r['automatic']=w.status
            hits0=len(hits)
            dispatch(b,'check')
            drain(b)
            r.update(manual=w.status,web_hits=hits,first=w.details.get('first'),last=w.details.get('last'),steps=b.steps)
            assert w.key==reach.identity(b.sample()) and not w.details.get('old_synthetic'),'stale result'
            assert label(dst) in hits[:hits0] and label(dst) in hits[hits0:],'missing regular website test'
            assert r['first']=='internet' and r['last']=='unknown','pair lost'
            assert r['automatic']==r['manual']==('internet' if works else 'partial'),'incorrect classification'
            assert not any(e.get('probe_details',{}).get('old_synthetic') for _,s,e in b.events[n:]),'published old result'
            assert works or not any(e.get('internet')=='internet' and s['net']==dst for _,s,e in b.events[n:]),'false online'
            assert b.ops('wpa')==[C,dst] and not any(b.ops(x) for x in ('open','leave','radio_off','radio_on','renew')),'unexpected action'
            assert not b.c.prefs['switch'] and b.c.prefs['auto'],'policy changed'
        r['result']='PASS'
    except AssertionError as e:r.update(result='FAIL',why=str(e) or 'model assertion')
    except Exception as e:
        r.update(result='ERROR',why=type(e).__name__)
        traceback.print_exc()
    finally:gate.set()
    rows.append(r)
    print(json.dumps(r,sort_keys=True),flush=True)
for args in itertools.product((A,B),(0,1),(0,1),(0,1)):evaluate(*args)
errors=[r['id'] for r in rows if r['result']=='ERROR']
fail=[r['id'] for r in rows if r['result']=='FAIL']
print('TOTAL',json.dumps(dict(total=len(rows),fail=fail,errors=errors)))
raise SystemExit(2 if errors else 1 if fail else 0)
