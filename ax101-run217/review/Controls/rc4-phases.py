"""Aggregate a private report locally. Do not copy the report to Git."""
import json,sys,re
from pathlib import Path
for name in sys.argv[1:]:
    t=Path(name).read_text()
    boot,epoch=re.search(r'boot=([a-f0-9]+) epoch=(\d+)',t).groups()
    rows=[json.loads(line) for line in t.split('TIMELINE\n')[-1].splitlines() if line.startswith('{')]
    cur=[r for r in rows if r.get('boot')==boot and not r.get('historic')]
    def group(key):
        return [r for r in cur if r.get('event')==key and r.get('origin')=='tray']
    if not any('Tray '+v in t[:80] for v in ('1.4.7','1.4.8','1.4.9','1.4.10','1.4.11','1.4.12','1.4.13','1.4.14','1.4.15','1.4.16','1.4.17','1.4.18','1.4.19','1.4.20','1.4.21')): continue
    for key in ['launch','start','sample','before_auto','before_join','associated','before_dhcp','lease_confirmed','ready','probe']:
        for origin in ('system','tray'):
            m=[r for r in cur if r['event']==key and r['origin']==origin]
            if m:print(key,origin,round(m[0]['utc']-int(epoch),3),m[0].get('mono'))
    ready=group('ready')
    def enum(key):
        ids=list(dict.fromkeys(r.get(key) for r in ready))
        return [ids.index(r.get(key))+1 for r in ready]
    print('instance op AP addr gw dns offered XID')
    for r in zip(enum('instance'),[r['op'] for r in ready],*[enum(k) for k in ('network','address_tag','gateway_tag','dns_tag','offered_dns_tag','ack_tag')]):print(*r)
    for instance,r in zip(enum('instance'),ready):
        phases=['before_join','associated','before_dhcp','lease_confirmed','ready']
        s=[next((q for q in group(phase) if q['instance']==r['instance'] and q['op']==r['op'] and q.get('phase')!='drain'),{}) for phase in phases]
        m=[x.get('mono') for x in s]
        if all(type(x) in (float,int) for x in m) and m==sorted(m):
            print(instance,r['op'],round(m[0],3),*[round((x-y)*1000) for x,y in zip(m[1:],m[:-1])])
    print("losses",[(q['op'],q['mono'],round(q['utc']-int(epoch),3),q.get('epoch'),q.get('rx_age_ms')) for q in group('lost')])
