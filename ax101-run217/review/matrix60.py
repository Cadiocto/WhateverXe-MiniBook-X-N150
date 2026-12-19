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
