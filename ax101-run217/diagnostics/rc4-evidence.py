"""Aggregate a private report locally. Do not copy the report to Git."""
import collections,json,statistics,sys,re
from pathlib import Path
for name in sys.argv[1:]:
    t=Path(name).read_text()
    boot,epoch=re.search(r'boot=([a-f0-9]+) epoch=(\d+)',t).groups()
    rows=[json.loads(line) for line in t.split('TIMELINE\n')[-1].splitlines() if line.startswith('{')]
    cur=[r for r in rows if r.get('boot')==boot and not r.get('historic')]
    def group(key):
        return [r for r in cur if r.get('event')==key and r.get('origin')=='tray']
    print(t.splitlines()[0],len(cur),'current entries')
    for key in ('start','scan_begin','before_join','associated','ready'):
        rr=group(key)
        if rr:print(key,'first seconds after boot',round(rr[0]['utc']-int(epoch),3))
    for k in ('associated','ready','probe'):
        a=[r['ms'] for r in group(k) if 'ms' in r]
        if a:print(k,'ms n min median max',len(a),min(a),statistics.median(a),max(a))
    for k in ('primary','dns_match','dns_supplied','ack_router','ack_match','lease'):
        print(k,dict(collections.Counter(i.get(k) for i in group('ready'))))
    for k in ('network','address_tag','gateway_tag','offered_dns_tag','dns_tag'):
        print('distinct',k,len({r[k] for r in group('ready') if k in r}))
    print('probes',dict(collections.Counter((r.get('probe'),r.get('count')) for r in group('probe'))))
    print('kernel',dict(collections.Counter(i.get('phase') for i in cur if i.get('event')=='kernel')))
    print('maximum counters',{k:max((r.get(k,0) or 0 for r in cur),default=0) for k in
          ('missed','losses','dma','rx_bad','tx_fail','mgt_expired','mgt_resent','ierrors','oerrors')})
    for r in group('failure'):
        print('failure',r.get('op'),r.get('mono'),r.get('phase'),r.get('mlme'),r.get('parked'))
