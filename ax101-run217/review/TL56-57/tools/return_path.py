"""Simulate disappearance of C and autoselection of A or B. No network I/O."""
import sys,json,itertools
from pathlib import Path
from unittest.mock import patch
if len(sys.argv)!=3 or not __debug__: raise SystemExit('usage: python3 -IB return_path.py HOLD_DIR APP_DIR')
sys.path.insert(0,str(Path(sys.argv.pop(1)).resolve()/'tests'))
from core import A,B,C,scene,manager,axio,reach,label
if len(sys.argv)!=1: raise RuntimeError('arguments')
def probe(sample,web_works):
    counts=dict(web=0,services=0,nss=0)
    def lookup(host):
        counts['nss']+=1
        return '8.8.8.8'
    def transport(s,h,ip):
        if h in reach.HOSTS:
            counts['services']+=1
            return 'internet' if h==reach.HOSTS[0] else 'unknown'
        counts['web']+=1
        return 'internet' if web_works else 'unreachable'
    def arp(cmd,timeout):
        assert cmd[0]=='/usr/sbin/arp',cmd
        return 0,'iwx0 '+sample['gateway']+' 255.255.255.255 D 00:11:22:33:44:55'
    # Make the OS path work and present two distinct diagnostic outcomes.
    with patch.object(reach.sys,'platform','sunos5'),patch.object(reach,'servers',return_value=['192.0.2.9']), \
         patch.object(reach,'route',return_value='iwx'),patch.object(reach,'resolve',return_value='8.8.8.8'), \
         patch.object(reach,'system',lookup),patch.object(reach,'command',arp), \
         patch.object(reach,'packets',return_value={},create=True),patch.object(reach,'secure',transport):
        result=reach.check(sample)
    return dict(counts,probe=result['probe'],first=result.get('first'),last=result.get('last'))
def run(dst,retain,works):
    with scene(auto=True,external=True) as b:
        previous_now=b.now
        def observed(*args):
            s=previous_now(*args)
            if s['net']==A: s.update(freq=2412,channel=1)
            if s['net']==B: s.update(freq=5180,channel=36)
            if s['net']==C: s.update(freq=2437,channel=6)
            return s
        b.now=observed
        b.delay=.25
        b.run('join',C)
        src=b.sample()
        assert src['net']==C and manager.ready(src) and src['lease']=='BOUND'
        b.reply_after=3
        b.lose(retain,dst,poll=False)
        b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False)
        loss=b.now()
        assert not loss['ip'] and not loss['route'] and not loss['net']
        assert loss['lease']==('BOUND' if retain else 'UNKNOWN')
        b.run()
        b.settle(38)
        s=b.sample()
        switched=(s['net']==dst and b.ops('wpa')==[C,dst] and s['epoch']!=src['epoch']
                  and src['freq']==2437 and s['freq']==(2412 if dst==A else 5180))
        local=bool(switched and manager.ready(s) and s['ack_match'] and s['route'] and s['ip']
            and s['onlink'] and s['address']!=src['address'] and s['gateway']!=src['gateway'])
        result=probe(s,works) if local else dict(probe='not_run',web=0,services=0,nss=0)
        # In this controlled pair one normal GET and one 204 are enough.
        # We never substitute this probe for actual browser traffic.
        policy=(b.c.prefs['auto'] and not b.c.prefs['switch'] and not any(b.ops(op)
                for op in ('open','radio_off','radio_on','leave')))
        ok=bool(local and policy and result['web']>0 and result['services']==2
                and result.get('first')=='internet' and result.get('last')=='unknown'
                and result['probe']==('internet' if works else 'partial'))
        return dict(id='C-'+label(dst)+'-'+loss['lease']+'-'+('accessible' if works else 'unreachable'),
                    selected=switched,local=local,policy=policy,steps=b.steps,version=axio.V,
                    source_mhz=src['freq'],target_mhz=s.get('freq'),
                    errors=[[v.get('stage'),v.get('rc')] for k,v in b.logs if k=='dhcp_error'],
                    passed=ok,**result)
cases=[run(*params) for params in itertools.product((A,B),(False,True),(True,False))]
for case in cases: print(json.dumps(case,sort_keys=True))
raise SystemExit(0 if all(case['passed'] for case in cases) else 1)
