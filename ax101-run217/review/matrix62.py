"""Semantic audit of candidate results. Provide repeat-all output path and a new folder."""
import csv,json,sys,pathlib,collections,itertools
assert __debug__
d=pathlib.Path(sys.argv[1])
out=pathlib.Path(sys.argv[2])
out.mkdir()
def rows(f):
    r=[json.loads(line) for line in (d/'tl60'/f).read_text().splitlines() if line.startswith('{')]
    assert len(set(i['id'] for i in r))==len(r)
    return {i['id']:i for i in r}
def table(name,keys,data):
    with (out/(name+'.tsv')).open('w',newline='') as fp:
        w=csv.writer(fp,delimiter='\t',lineterminator='\n')
        w.writerow(keys)
        w.writerows(data)
old=['1.4.'+str(i) for i in range(9,14)]
copies=['source','installer']
for kind,n in [('journey',56),('web',16)]:
    history=old if kind=='journey' else old[-1:]
    groups={v:rows('history/'+v+'-'+kind+'.log') for v in history}
    groups.update({v:rows('strict/'+v+'-'+kind+'.log') for v in copies})
    r=groups['source']
    assert len(r)==n and all(set(x)==set(r) for x in groups.values())
    assert all(v['result']=='PASS' for c in copies for v in groups[c].values())
    if kind=='journey':
        failures=sorted(k for k,v in groups['1.4.13'].items() if v['result']=='FAIL')
        assert len(failures)==10 and all(groups['1.4.13'][k]['manual_event']=='client_unknown' for k in failures)
        assert [sum(z['result']=='PASS' for z in g.values()) for g in groups.values()]==[50,50,50,26,46,56,56]
    else:
        for c in copies:
            assert sum(v['manual']=='internet' for v in groups[c].values())==8
            for v in groups[c].values():
                assert v['manual']==v['automatic']==('internet' if 'works1' in v['id'] else 'partial')
    table(kind,['id',*groups,'prior_reason','observed'],[[k,*[g[k]['result'] for g in groups.values()],
        groups['1.4.13'][k].get('manual_event','') if groups['1.4.13'][k]['result']=='FAIL' else '',','.join(v['steps']) if kind=='journey' else v['manual']] for k,v in sorted(r.items())])
traces=[json.loads(line.split(' ',1)[1]) for line in (d/'tl60.log').read_text().splitlines() if line.startswith('TRAFFIC60 ')]
assert len(traces)==240 and traces[:120]==traces[120:]
rs=traces[:120]
assert collections.Counter((v['src'],v['dst']) for v in rs)=={k:10 for k in itertools.permutations(('A','B','C','Cprime'),2)}
assert sum(v['same_ip'] for v in rs)==40
for v in rs:
    assert v['watch']==v['button'] and v['gtk']==v['watch']['result']
    assert all(v[k] for k in ['ack','route','port']) and v['lease']=='BOUND'
    assert v['actions']==['drop','wpa','cache','start','ACK']
cols='index seq src dst run same_ip age delay elapsed fault port lease ack route gtk'.split()
details='gw_path neighbour nss_ok service_ok web_ok primary_web backup_web direct_ok delta_ipackets delta_opackets'.split()
table('traffic',cols+details+['watch','button'],[[v[k] for k in cols]+[v['watch'][k] for k in details]+[v['watch']['result'],v['button']['result']] for v in rs])
print('MATRIX60=PASS 56 journey, 16 web, 120 directed, 40 same IP')
def transitions(f):
    seq=[json.loads(line) for line in (d/'tl62'/f).read_text().splitlines() if line.startswith('{')]
    assert len(seq)==len(set(r['id'] for r in seq))==60
    return {r['id']:r for r in seq}
past=[transitions('history/1.4.'+str(i)+'-transitions.log') for i in [13,14]]
fresh=[transitions('strict/'+v+'-transitions.log') for v in copies]
assert fresh[0]==fresh[1] and all(g.keys()==fresh[0].keys() for g in past)
assert [sum(v['result']=='PASS' for v in g.values()) for g in past+fresh]==[50,48,60,60]
tr=[]
for key,v in sorted(fresh[0].items()):
    guard=v['mode'] in ('busy','changed-agent')
    assert v['initial'] and v['profile_ok'] and not v['persisted'] and not v['why']
    if guard:assert not v['steps'] and not v['final']
    else:
        assert v['final'] and v['auto']==v['mode'].startswith('auto') and v['auto']!=v['clicked']
        assert v['steps']==([] if v['mode'].endswith('free') else ['drop'])+['wpa','cache','start','ACK']
    tr.append([key,*[g[key]['result'] for g in past+fresh],v['origin'],v['exit'],v['auto'],v['clicked'],','.join(v['steps'])])
table('TL62-independent',['case','1.4.13','1.4.14','source','installer','origin','exit','auto','clicked','actions'],tr)
lines=(d/'tl62.log').read_text().splitlines()
def pairs(tag,n):
    arr=[l.split(' ',1)[1] for l in lines if l.startswith(tag+' ')]
    assert len(arr)==2*n
    return arr[:n],arr[n:]
a,b=pairs('MATRIX62',72)
assert a==b
paths=[l.split() for l in a]
assert len(set(tuple(r[:2]) for r in paths))==72
table('TL62-entry',['input','mode','clicks','actions','result'],paths)
a,b=pairs('TRANSFER62',80)
def verify(line):
    row=json.loads(line)
    assert row['new_transaction'] and row['loopback']['body']==16384 and row['loopback']['local_nss']
    assert row['loopback'].pop('local_tls_ms')>0 and row.pop('wall_ms')>0
    assert row['watch']['result']=='internet' and row['watch']['web_ok']>=1 and row['watch']['nss_ok']
    assert row['watch']['gw_path']=='iwx' and row['watch']['neighbour']=='protected'
    assert all(row['watch']['delta_'+k+'packets']>0 for k in ('i','o'))
    assert row['states'][-1][1]==[True,'BOUND',True,True,True]
    assert row['actions'].count('wpa')==1 and row['actions'].count('start')>=1
    assert not set(row['actions']) & {'radio_off','radio_on','open','leave'}
    return row
raw=list(map(verify,a))
assert raw==list(map(verify,b))
assert len([r for r in raw if r['mode']!='click'])==12
assert sum(r['extra_dhcp'] for r in raw)==6
assert [r['target'] for r in raw[:10]]==['C','B','C','A','B','A','Cprime','B','Cprime','A']
cols='source target mode fault generation seq same_address new_transaction model_s extra_dhcp manual_help radio_reset incorrect'.split()
table('TL62-traffic',['index',*cols,*details,'tray','localhost_bytes','actions'],[
    [i,*[r[k] for k in cols],*[r['watch'][k] for k in details],r['watch']['result'],r['loopback']['body'],','.join(r['actions'])]
    for i,r in enumerate(raw,1)])
dirs=[]
for src,dst in sorted(set((r['source'],r['target']) for r in raw)):
    arm=[r for r in raw if r['source']==src and r['target']==dst]
    dirs.append([src,dst,len(arm),sum(r['loopback']['body']==16384 for r in arm),sum(r['mode']!='click' for r in arm),
        *[sum(r[k] for r in arm) for k in ['manual_help','radio_reset','extra_dhcp','incorrect']],
        min(r['model_s'] for r in arm),max(r['model_s'] for r in arm)])
table('TL62-directions','src dst attempts delivered auto interventions radio_resets extra_dhcp false_status min_s max_s'.split(),dirs)
print('MATRIX62=PASS 60 independent, 72 exits, 80 transfers, 12 automatic, 6 extra DHCP operations')
