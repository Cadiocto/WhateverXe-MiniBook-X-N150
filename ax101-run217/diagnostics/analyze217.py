#!/usr/bin/python3
"""Read one RUN217 text report. Emit fixed keys, counters and elapsed times only."""
import collections,json,math,os,re,stat,sys
def analyze(text):
    if not text.startswith(("AX101 RUN217 / Tray 1.4.4 RUN217\n","AX101 RUN217 / Tray 1.4.5 RUN217-RC2\n","AX101 RUN217 / Tray 1.4.6 RUN217-RC3\n","AX101 RUN217 / Tray 1.4.7 RUN217-RC3-TL31\n","AX101 RUN217 / Tray 1.4.8 RUN217-RC4\n","AX101 RUN217 / Tray 1.4.9 RUN217-RC4-TL42\n","AX101 RUN217 / Tray 1.4.10 RUN217-RC5\n","AX101 RUN217 / Tray 1.4.11 RUN217-RC5-TL52\n","AX101 RUN217 / Tray 1.4.12 RUN217-RC5-TL55\n","AX101 RUN217 / Tray 1.4.13 RUN217-RC5-TL57\n","AX101 RUN217 / Tray 1.4.14 RUN217-RC5-TL60\n","AX101 RUN217 / Tray 1.4.15 RUN217-RC5-TL62\n","AX101 RUN217 / Tray 1.4.16 RUN217-RC5-TL64\n","AX101 RUN217 / Tray 1.4.17 RUN217-RC5-TL66\n","AX101 RUN217 / Tray 1.4.18 RUN217-RC5-TL70\n","AX101 RUN217 / Tray 1.4.19 RUN217-RC5-TL72\n","AX101 RUN217 / Tray 1.4.20 RUN217-RC5-TL74\n","AX101 RUN217 / Tray 1.4.21 RUN217-RC5-TL76\n")): raise ValueError()
    matches=re.findall(r'^boot=([a-f0-9]{12}) epoch=(\d{1,12})$',text,re.M)
    if len(matches)!=1: raise ValueError()
    boot,epoch=matches[0]
    epoch=int(epoch)
    if not epoch or boot=='000000000000': raise ValueError()
    rows=text.split('\nTIMELINE\n')
    if len(rows)!=2: raise ValueError()
    lines,sep,end=rows[1].partition('\nTHIS BOOT / OBSERVATIONS\n')
    if not sep or 'PROBES ' not in end: raise ValueError()
    events=[]
    skipped=0
    invalid=0
    def number(x):
        return type(x) in (float,int) and 0<=x<1e11 and math.isfinite(x)
    for line in lines.splitlines():
        try:
            if len(line)>4096:raise ValueError()
            e=json.loads(line)
            if type(e)!=dict or not isinstance(e.get('event'),str):raise ValueError()
            if e.get('boot')!=boot or e.get('historic') or e.get('origin') not in ('tray','system'):
                skipped+=1
                continue
            if not number(e.get('mono')) or not number(e.get('utc')):raise ValueError()
            if e['event'] in ('candidate','cooldown','preference') or (
                    e['event']=='switch' and 'present' not in e):
                for flag in ('associated','radio_gate','local_ready'):
                    e.pop(flag,None)
            events.append(e)
        except (ValueError,TypeError,OverflowError,RecursionError):
            invalid+=1
    events.sort(key=lambda e:e['mono'])
    tray=[e for e in events if e['origin']=='tray']
    scans=[e for e in tray if e['event']=='scan_end']
    # TL14 and RC2 log the association on scan_begin. Never infer
    # from a different instance, later boot, failed request or cached row.
    begun={}
    for e in tray:
        if not re.fullmatch('[0-9a-f]{12}',str(e.get('instance',''))) or type(e.get('op'))!=int:
            continue
        key=(e['instance'],e['op'])
        if e['event']=='scan_begin':
            begun[key]=e
        elif e['event']=='scan_end':
            b=begun.pop(key,None)
            if b and 'associated' not in e and 0<=e['mono']-b['mono']<36:
                e['associated']=b.get('associated')
    surveys=[e for e in scans if e.get('source')=='umac' and e.get('fresh') is True and e.get('cached') is False and e.get('rc')==0 and e.get('associated') is True and type(e.get('seq'))==int and 0<=e['seq']<2**32 and number(e.get('age_ms')) and e['age_ms']<18000]
    times=sorted(e['ms'] for e in surveys if type(e.get('ms'))==int and 0<=e['ms']<=36000)
    def first(key):
        val=next((e['utc']-epoch for e in events if e.get(key) is True and e['utc']>=epoch),None)
        return round(val,3) if val is not None else None
    samples=[]
    for i,rec in enumerate(tray):
        if rec['event']!='start' or not re.fullmatch('[a-f0-9]{12}',str(rec.get('instance',''))):continue
        row={}
        for e in tray[i+1:]:
            if e.get('instance')!=rec['instance']: continue
            if e['event'] in ('start','stop'): break
            if e.get('event')=='before_dhcp' and e.get('phase')=='drain':
                row.setdefault('source_drain',round(e['mono']-rec['mono'],3))
                continue
            if e['event'] in ('before_auto','before_join','associated','before_dhcp','lease_confirmed','ready'):
                row.setdefault(e['event'],round(e['mono']-rec['mono'],3))
            if e.get('local_ready') is True: row.setdefault('local_ready',round(e['mono']-rec['mono'],3))
            if e['event']=='probe' and e.get('probe')=='internet':
                row.setdefault('ordinary_https' if 'service_ok' in e else 'observed_204',round(e['mono']-rec['mono'],3))
        samples.append(row)
    states=['partial','other_route','tls_error','temporary','checking','internet','unreachable','dns_down','gateway_down','unknown','portal_possible','portal','offline']
    # Kernel messages can be duplicated across log sources. Attribute no
    # incident count to them. Cumulative properties are maxima, never sums.
    messages=['fw_fatal','sta_remove','fw_fault','fw_recovery','queue_disable',
              'hw_fatal','dma_stop','alive','bad_address','route_context']
    counters=['fw_faults','sta_errors','fw_burst','rx_crc','rx_bad','tx_fail',
              'losses','missed','dma','mgt_expired','mgt_resent','mgt_rejected']
    proofs=[e for e in tray if e['event']=='probe' and type(e.get('count'))==int]
    def totals(field):
        return sum(e[field] for e in proofs if type(e.get(field))==int and 0<=e[field]<=4)
    return dict(observed_only=True,
       endpoint_totals={key:totals(key) for key in ('attempted','passed','failed','probe_skipped')},
       handovers={phase:sum(e['event']=='handover' and e.get('phase')==phase for e in tray)
                for phase in ('not_sent','rejected','uncertain','issued','source_failed','source_restored',
                              'client_busy','client_unknown','client_stopped')},
       renewals={phase:sum(e['event']=='renew_result' and e.get('phase')==phase for e in tray)
                for phase in ('renewed','lease_retained','renew_failed','client_unknown')},
       repairs={phase:sum(e['event']=='repair' and e.get('phase')==phase for e in tray)
                for phase in ('recheck','arp','refused','issued','repaired','unverified','stale','exhausted')},
       bad_address={k:sum(e['event']=='kernel' and e.get('phase')=='bad_address' and e.get('subsystem')==k
                         for e in events) for k in ('iwx','iwm','dhcpagent')},
       counter_max={k:max((e[k] for e in events if type(e.get(k))==int and
                       0<=e[k]<2**32),default=None) for k in counters},
       kernel_messages={k:sum(e['event']=='kernel' and e.get('phase')==k for e in events)
                        for k in messages},
       paths=dict(detailed=len(proofs),
                  web_verified=sum(e.get('probe')=='internet' and e.get('web_ok') in (1,2) and 'service_ok' in e for e in proofs),
                  control_degraded=sum(e.get('probe')=='internet' and e.get('service_ok') in (0,1) for e in proofs),one_204=sum(e.get('probe')=='internet' and e['count']==1 for e in proofs),
                  nss_all=sum(e.get('nss_ok')==3 for e in proofs),
                  web_all=sum(e.get('web_ok')==3 for e in proofs),
                  alternate_dns=sum(e.get('lease_dns_ok') is True for e in proofs),
                  dns_distinct=sum(e['event']=='ready' and e.get('dns_match') is False for e in tray)),timeline_records=len(events),other_or_historic=skipped,invalid=invalid,
       tray_records=len(tray),cap_possible=len(lines.splitlines())>=2400,
       boot_wall_seconds=dict(first_associated=first('associated'),first_local_ready=first('local_ready')),
       tray_start_to_event_seconds=samples,scan_end=len(scans),umac_connected_fresh=len(surveys),
       partial_umac=sum(e.get('full') is True for e in surveys),
       survey_ms=dict(n=len(times),median=round((times[(len(times)-1)//2]+times[len(times)//2])/2,1) if times else None,
                      p95=times[math.ceil(.95*len(times))-1] if times else None),
       probes={k:sum(e['event']=='probe' and e.get('probe')==k and ('op' not in e or 'count' in e) for e in tray) for k in states},
       counts={k:sum(e['event']==k for e in tray) for k in ['failure','before_join','before_auto','before_dhcp','ready','lost','power','switch','gap']},
       auth_timeouts=sum(e['event']=='failure' and e.get('phase')=='auth_timeout' for e in tray),
       seen_log_drops=any(number(e.get('skipped')) and e['skipped']>0 for e in events))
def main():
    if len(sys.argv)!=2 or os.getuid()==0 or os.getuid()!=os.geteuid():
        sys.exit('Run as an ordinary account with a RUN217 text report.')
    try:
        fd=os.open(sys.argv[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):raise ValueError()
            data=f.read(8388609)
        if len(data)>8388608: raise ValueError()
        result=analyze(data.decode('utf-8'))
    except (OSError,ValueError,RecursionError,OverflowError,TypeError):
        sys.exit('Unreadable or unsupported report, or unknown boot.')
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
if __name__=='__main__':main()
