"""Contract checks with generated records only. Never native evidence."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
import oi_lab as lab
def check(case):
    ip='10.217.1.42'
    def row(kind,t,**kw):return dict(at=t,kind=kind,**kw)
    def header(kind):return row(kind,0,scenario=case,run='1000000000000001',peer='10.217.10.2',link='iwx0')
    def snap(t,up,xid,route):
        flags='<UP,RUNNING,DHCP>' if up else '<UP,DHCP>'
        phase='ok' if up else 'inaccessible'
        raw='lab0/v4:dhcp:'+phase+':'+ip+'/24:U----:U--'
        info='lab0 '+('BOUND 4 1 0' if up else 'PRE_BOUND 4 0 0')
        data={k:[0,v,''] for k,v in dict(dhcp=info,Router='10.217.1.1',before=xid,Xid=xid,Yiaddr=ip).items()}
        r=lab.parse('lab0',raw,flags,info,'default 10.217.1.1 UG 1 1 lab0' if route else '',
                    'interface: lab0\ngateway: 10.217.1.1',data,t)
        assert r['eligible']==(up and route)
        return row('sample',t,**r)
    gate={'route-loss':'route_loss','ap-loss':'ap_loss','switch':'switch','overlap':'switch'}.get(case,'up')
    c=[header('client'),snap(1,gate!='up','41',True)]
    s=[header('server')]
    d=[header('dhcp'),row('ack',2,xid=41,ip=ip,server='a'),row(gate,55),row('request',56,xid=42)]
    c.append(snap(57,gate!='ap_loss','41',False))
    if case!='silent':
        d.append(row('ack',60,xid='42',ip=ip,server='b'))
        c.append(snap(61,True,'42',True))
        s.append(row('receipt',62,ip=ip,nonce='sample'))
        c.append(row('traffic',63,ip=ip,xid='42',stable=True,nonce='sample',after=c[-1].copy()))
    c.append(row('end',120))
    for log in (s,d):log.append(row('end',130))
    value=lab.assess(c,s,d)
    assert value==('SILENCE_OBSERVED' if case=='silent' else 'NEW_ACK_AND_TRAFFIC')
    if case=='silent':d.insert(-1,row('ack',61,xid='42',ip=ip,server='a'))
    else:s[1]['nonce']='wrong'
    try:lab.assess(c,s,d)
    except ValueError:pass
    else:raise AssertionError(case)
    print('FIXTURE',case,'positive and mismatch confirmed')
for scenario in lab.SCENARIOS:check(scenario)
print('LAB_PARSER=PASS synthetic only. Native OpenIndiana NOT RUN.')
