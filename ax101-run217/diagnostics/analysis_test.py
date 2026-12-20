from pathlib import Path
import tempfile,sys,json,subprocess
from unittest.mock import patch
src=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(src/'diagnostics'),str(src/'app')]
import analyze217,telemetry
with tempfile.TemporaryDirectory() as td:
    h=Path(td)
    b=('a'*12,1000000000)
    folder=h/'.local/share/ax101-217'
    log=telemetry.Journal(folder,boot=b)
    state=dict(present=True,abi=True,config='dhcp',ip=False,route=False,lease='SELECTING',net=['NEVER_SHOW','02:00:00:00:00:01','wpa'])
    other=telemetry.Journal(folder,boot=('b'*12,100))
    assert other('failure',phase='auth_timeout')
    assert log('start') and log('before_auto') and log('before_join')
    assert log('associated',state=state)
    for n in range(10):
        assert log('scan_end',state=state,source='umac',seq=n,age_ms=1000,rc=0,fresh=True,cached=False,full=(n==1),ms=(n+1)*20)
    assert log('scan_end',source='cached',rc=0,cached=True)
    assert log('probe',probe='internet',password='NEVER_SHOW')
    assert log('probe',probe='internet',op=8)
    assert log('repair',phase='issued')
    assert log('handover',phase='source_restored')
    assert log('handover',phase='client_stopped')
    assert log('renew_result',phase='renewed')
    assert log('kernel',phase='bad_address',subsystem='dhcpagent',errno=5)
    assert other('probe',probe='internet',count=2)
    assert log('probe',probe='portal')
    assert log('probe',probe='partial',nss_ok=1,web_ok=0,count=2,attempted=3,passed=1,failed=2,probe_skipped=1)
    assert log('probe',probe='tls_error')
    assert log('sample',state=dict(state,fw_faults=2,fw_burst=1,sta_errors=1))
    assert log('sample',state=dict(state,fw_faults=2,fw_burst=1,sta_errors=1))
    assert log('kernel',phase='fw_fatal')
    with patch.object(telemetry,'boot_id',return_value=b):
        path=telemetry.report(h,system=h/'empty',run=lambda *_:(127,''))
    text=path.read_text()
    assert 'NEVER_SHOW' not in text
    data=subprocess.check_output([sys.executable,'-IB',src/'diagnostics/analyze217.py',path]).decode()
    assert b[0] not in data and 'NEVER_SHOW' not in data
    v=json.loads(data)
    assert v['other_or_historic']==2 and v['auth_timeouts']==0 and v['scan_end']==11
    assert v['umac_connected_fresh']==10 and v['partial_umac']==1 and v['probes']['internet']==1
    assert v['probes']['portal']==1
    assert v['handovers']['source_restored']==1 and v['handovers']['issued']==0
    assert v['handovers']['client_stopped']==1 and v['handovers']['client_unknown']==0
    assert v['renewals']['renewed']==1 and v['renewals']['lease_retained']==0
    assert v['repairs']['issued']==v['bad_address']['dhcpagent']==1
    assert v['endpoint_totals']==dict(attempted=3,passed=1,failed=2,probe_skipped=1)
    assert v['probes']['partial']==v['probes']['tls_error']==1
    assert v['counter_max']['fw_faults']==2 and v['counter_max']['sta_errors']==1
    assert v['counter_max']['tx_fail'] is None
    assert v['kernel_messages']['fw_fatal']==1
    assert v['paths']['nss_all']==0
    assert text.startswith('AX101 RUN217 / Tray 1.4.21 RUN217-RC5-TL76\n')
    for release in ('1.4.4 RUN217','1.4.5 RUN217-RC2','1.4.6 RUN217-RC3','1.4.7 RUN217-RC3-TL31','1.4.8 RUN217-RC4','1.4.9 RUN217-RC4-TL42','1.4.10 RUN217-RC5','1.4.11 RUN217-RC5-TL52','1.4.12 RUN217-RC5-TL55','1.4.13 RUN217-RC5-TL57','1.4.14 RUN217-RC5-TL60','1.4.15 RUN217-RC5-TL62','1.4.16 RUN217-RC5-TL64','1.4.17 RUN217-RC5-TL66','1.4.18 RUN217-RC5-TL70','1.4.19 RUN217-RC5-TL72','1.4.20 RUN217-RC5-TL74'):
        assert analyze217.analyze(text.replace('1.4.21 RUN217-RC5-TL76',release,1))==v
    assert v['survey_ms']=={'n':10,'median':110,'p95':200}
    assert len(v['tray_start_to_event_seconds'])==1 and 'observed_204' in v['tray_start_to_event_seconds'][0]
    invalid=text.replace('\nTIMELINE\n','\nTIMELINE\n{"event":"FAIL","mono":NaN,"boot":"aaaaaaaaaaaa","origin":"tray"}\n')
    assert analyze217.analyze(invalid)['invalid']==1
    for sample in ['invalid',text.replace('RUN217-RC5-TL76','RUN217-RC5-TL64',1),text.replace('1.4.21 RUN217-RC5-TL76','9.0 unsupported',1),text.replace('epoch=1000000000','epoch=0'),text.split('\nTHIS BOOT')[0]]:
        try: analyze217.analyze(sample)
        except ValueError: pass
        else: raise AssertionError()
    # Production schema includes association only on the matching begin.
    for i in range(3):
        assert log('scan_begin',op=30+i,state=state)
        assert log('scan_end',op=30+i if i==0 else 90+i,source='umac',seq=20+i,
                   age_ms=500,rc=0,fresh=True,cached=False,full=False,ms=200)
    with patch.object(telemetry,'boot_id',return_value=b):
        new=telemetry.report(h,system=h/'empty',run=lambda *_:(127,'')).read_text()
    assert analyze217.analyze(new)['umac_connected_fresh']==11
    print('ANALYSIS=PASS synthetic RUN217 report, isolated boots, cached and partial scans, invalid inputs, no reported identifiers')
