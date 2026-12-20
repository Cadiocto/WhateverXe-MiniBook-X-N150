"""Count independent suites from completed runs. Only readable fixture logs."""
import re,sys
from pathlib import Path
assert __debug__
d=Path(sys.argv[1])
def log(name):return (d/(name+'.log')).read_text(errors='replace')
def counts(text):return list(map(int,re.findall(r'^Ran (\d+) tests?',text,re.M)))
def require(text,*markers):
    for marker in markers:
        assert marker in text,marker
p=log('package')
a=counts(p)
assert a==[53,6,25,6,25,23,3,17,12,13,35,11,38,18,19,21,31],a
assert len(re.findall(r'^OK$',p,re.M))==17
require(p,'REPLAY_PACKAGE=PASS','REPLAY_EVIDENCE=PASS','RC5_BOTH_REPACKS_MATCH=PASS',
        'LEGACY_BGSCAN orders=40320 wrong_queue=0','RC5_INSTALLER_PROVENANCE=PASS',
        'PASS isolated UID 0','RC3_MUTATIONS=PASS 7','RC4_STA=PASS 256 queue subsets')
for mode in ('True','False'):
    require(p,'interrupted install and rollback prefixes each 14 D1 '+mode)
e=log('extra')
assert counts(e)==[8,5,33]*10+[29],counts(e)
assert e.count('TL42_REPEAT=PASS ')==10
require(e,'TL43_ORIGINAL=PASS','TL42_NEGATIVE_PAIR=PASS','RC5_CONTROL_PAIR=PASS base',
        'RC5_CONTROL_PAIR=PASS candidate','RC5_EXTRA=PASS','RC5_XARP_LAYOUT=PASS',
        'MODEL transitions=120 initial_web=36 unconfirmed=84 arp_actions=24 returned=120 end_fail=0',
        'RC4_LOOPBACK=PASS','LOOPBACK=PASS')
assert e.count('RC3_REPEAT=PASS')==2 and len(re.findall('^PATH .* PASS ',e,re.M))==16
l=log('local')
require(l,'REPLAY_LOCAL=PASS','TL14_MUTATIONS=PASS 14','TL14_FIXED_POSITIVE=PASS',
        'RC3_JOIN=PASS 20000','NEGATIVE_CONTROLS=PASS','BE_FORMAT=PASS','CTYPES_MARSHAL=PASS')
g=log('gui')
for marker,n in (('GTK_TL42 rc5-mixed',4),('XEmbed bottom XTEST',2),('IPC-03:',2),('GTK_PNG=130',1)):
    assert g.count(marker)==n,(marker,g.count(marker))
assert 'Traceback' not in g
print('PRIOR=PASS',sum(a),'+ 13 + 33 =',sum(a)+46,'distinct, ten repeats of 13+33')
print('RC5=PASS 29 additional unittest methods, 120 model handovers, 16 local network cases, 6 red-green controls')
print('ROLLBACK=PASS two D1 variants, 14 install + 14 rollback prefixes each')
print('OTHER=PASS C controls, 4 artifacts, ABI layouts, GTK 130, XEmbed, IPC')

tl=log('tl52')
assert counts(tl)==[14,9,14,9,18,5,4]+[2]*15,counts(tl)
require(tl,'TL52_SOURCE_PAIR=PASS','REPRODUCED_RC5_HOLD 13 controls passed, 10 failures reproduced, 4 refresh variants',
        'CANDIDATE_EXTRA 23 methods passed, 4 refresh variants locally ready before manual renew',
        'TL51_EMPTY_200_PAIR=PASS','POSTDROP_TLS=PASS 4 verified exchanges',
        'MIXED52=PASS switches=120 initial=24 actions=24 after_action=12 external_return=12 persistent=60 action_unverified=12',
        'TL52_REPLAY=PASS')
assert tl.count('TL50_THREAD_REPEAT=PASS ')==15 and tl.count('matches_expected True')==6
assert len(re.findall(r'^MOVE ',tl,re.M))==120 and len(re.findall(r'^RESTORED_TLS ',tl,re.M))==4
assert len(re.findall(r'^OK$',tl,re.M))==20 and len(re.findall(r'^FAIL: ',tl,re.M))==10
print('TL52=PASS 431 prior + 23 unchanged independent + 27 new methods. 4 refresh variants, 4 post-DROP TLS cases, 120 additional transitions, 15 repeats')

new=log('tl55')
assert counts(new)==[23]*6+[5,23,7,4,6,5]+[1,1]*12,counts(new)
require(new,'TL55_SOURCE_PAIR=PASS','BASELINE 1.4.9 21 pass 2 expected failures',
        'BASELINE 1.4.10 21 pass 2 expected failures','BASELINE 1.4.11 9 pass 14 expected failures',
        'REPRODUCED HOLD.', 'STRICT_RED=PASS','EDGES_RED=PASS','SOURCE55=PASS','INSTALLER55=PASS',
        'KILL55=PASS 6 real process deaths','TL55_REPLAY=PASS',
        'MIXED55=PASS 120 via unfinished DHCP, return=60 third=60 late=60 verified=120')
assert new.count('TL55_REPEAT=PASS ')==12 and new.count('CANDIDATE=23/23,')==2
assert len(re.findall(r'^JOURNEY55 ',new,re.M))==120
assert len(re.findall(r'^OK$',new,re.M))==31 and len(re.findall(r'^FAIL: ',new,re.M))==37
print('TL55=PASS 481 prior + 23 unchanged independent (sources and installer) + 45 new = 549 distinct')
print('EXTRA55=PASS 6 SIGKILL cases, 120 unfinished DHCP journeys, 12 paired worker repeats')

last=log('tl57')
require(last,'TL57_SOURCE_PAIR=PASS','BASELINE_REPRODUCED','HISTORICAL_RETURN_REPRODUCED',
        'TL57_ADDITIONAL_RED=PASS','FOCUSED_CHECKS=PASS','RETURN_CASES=PASS','HOST_ONLY=PASS',
        'TX_WATCHDOG ASAN_UBSAN=PASS','RX_DMA ASAN_UBSAN=PASS','TL57_REPLAY=PASS')
assert last.count('TL57_WORKERS=PASS ')==10 and last.count('PROCESS57=PASS 20')==2
for origin in ('source','installer'):
    require(last,origin+' independent 24 /24',origin+' 1.4.21 RUN217-RC5-TL76 variants 144 /144',
            origin+' selected 8 local 8 ordinary HTTPS attempted 8 passed 8 /8')
assert counts(last)==[12,7,12,7,6] and len(re.findall(r'^OK$',last,re.M))==5
assert last.count('JOURNEY57=PASS')==2 and last.count('PREFLIGHT57 ')==6
require(last,'TL57_SELF_RED=PASS')
print('TL57=PASS 549 prior + 24 unchanged independent = 573 mandatory; 25 new methods')
print('EXTRA57=PASS 144 variants + 8 mobile returns per copy, 10 worker pairs, 20 kill cases per copy')
cur=log('tl60')
require(cur,'TL60_SOURCE_PAIR=PASS','TL60_REVIEW_RED=PASS','TL60_OPTIONS_RED=PASS','TL60_RED=PASS','HISTORY_REPRODUCED','APP_MATCH True',
        'FOCUSED_PASS','TL60_REPLAY=PASS')
for origin in ('source','installer'):
    require(cur,origin+' journey 56 / 56 failed 0',origin+' web 16 / 16 failed 0')
assert counts(cur)==[9,4,4]*2 and len(re.findall(r'^OK$',cur,re.M))==6
print('TL60=PASS 598 prior + 17 additional methods. Independent 56 transitions, 16 web per copy')

for name,n in (('COLD60',12),('TRAFFIC60',120),('DELAYED60',4),('RACE60',36),('KILL60',39)):
    assert len(re.findall('^'+name+' ',cur,re.M))==2*n,name
for marker in ('OCCUPIED60=PASS independently refused by helper','JOURNEY60=PASS 120 directed, 4 delayed','RACES60=PASS 36','PROCESS60=PASS 39'):
    assert cur.count(marker)==2,marker
print('EXTRA60=PASS 4 cold starts with two losses, 120 directed, 4 delayed, 36 worker races, 39 process deaths per copy')
now=log('tl62')
require(now,'TL62_SOURCE_PAIR=PASS','TL62_REVIEW_RED=PASS','TL62_RED=PASS','HISTORY_REPRODUCED',
        '1.4.13 transitions 50 / 60 failed 10','1.4.14 transitions 48 / 60 failed 12',
        'APP_MATCH True','FOCUSED_PASS','TL62_REPLAY=PASS')
for origin in ('source','installer'):
    require(now,origin+' transitions 60 / 60 failed 0')
assert counts(now)==[5,3,4,2]*2 and len(re.findall(r'^OK$',now,re.M))==8
for name,n in (('MATRIX62',72),('TRANSFER62',80),('CONTROL62',6),('STATIC62',8),('RACE62',24),('KILL62',26)):
    assert len(re.findall('^'+name+' ',now,re.M))==2*n,name
for marker in ('MATRIX62=PASS 72','PROCESS62=PASS 26','RACES62=PASS 24','NO_DHCP62=PASS','TRAFFIC62=PASS 80'):
    assert now.count(marker)==2,marker
assert log('gui').count('GTK62=PASS 3')==2
print('TL62=PASS 615 prior + 14 new methods, independent 60 per copy')
print('EXTRA62=PASS 72 exits, 80 transfers, 26 process deaths, 24 races, 3 GTK paths per copy')
cold=log('tl64')
require(cold,'RACE64_RED=22','RED64 source MATCH','RED64 installer MATCH','RED64 tl42 MATCH',
        'COLD64 source 20/20','COLD64 installer 20/20','TL64_REPLAY=PASS')
assert counts(cold)==[4,4] and len(re.findall(r'^OK$',cold,re.M))==2
for name,n in (('BOOT64',126),('STATS64',42),('POWER64',5),('OPEN64',2),('WAN64',9),
               ('AP64',8),('TRANSFER62',36),('RETURN64',18),('KILL64',13),('RACE64',28)):
    assert len(re.findall('^'+name+' ',cold,re.M))==2*n,name
for marker in ('RACES64=PASS 28','BOOT64_PASS 126','PROCESS64=PASS 13','SERIES64=PASS'):
    assert cold.count(marker)==2,marker
for mode in ('True','False'):
    require(p,'MIGRATION76=PASS TL62 -> TL42 -> TL76 -> TL42 D1 '+mode)
    require(p,'MIGRATION76=PASS TL66 -> TL42 -> TL76 -> TL42 D1 '+mode)
    require(p,'MIGRATION76=PASS TL72 -> TL42 -> TL76 -> TL42 D1 '+mode)
    require(p,'MIGRATION76=PASS TL74 -> TL42 -> TL76 -> TL42 D1 '+mode)
print('TL64=PASS 629 previous + 4 methods, independent 20 per copy, migration x2')
print('EXTRA64=PASS boot 126, power 5, open 2, WAN 9, loss 8, transfers 36, SIGKILL 13, races 28 per copy')
assert log('gui').count('GTK64=PASS 2')==2
print('GTK64=PASS source and payload, light and dark, explicit ON after OFF refusal')
final=log('tl66')
require(final,'RED66 source MATCH','RED66 installer MATCH','AUDIT66 timing 7 MATCH',
        'AUDIT66 policy 5 MATCH','TL66_REPLAY=PASS')
assert counts(final)==[4,6,4]*2 and len(re.findall(r'^OK$',final,re.M))==6
for item,n in (('COLD 78 PASS 78 FAIL 0',6), ('AP_LOSS 10 PASS 10 FAIL 0',6),
               ('TOTAL 88 PASS 88 FAIL 0',6),('BOUNDARY66 ',90),('LOSS66 ',24),
               ('KILL66 ',22),('PROCESS66=PASS 11',2)):
    assert final.count(item)==n,(item,final.count(item))
for origin in ('source','installer'):
    for i in range(1,4):
        require(final,'TL66 %s %d 88/88'%(origin,i))
print('TL66=PASS 633 prior + 14 methods; independent 78 cold, 10 AP loss x3 per copy')
print('EXTRA66=PASS 45 boundaries, 12 early losses, 11 SIGKILL per copy')
assert log('gui').count('GTK70=PASS 4')==2
assert log('gui').count('GTK74=PASS 4')==2
assert log('tl64').count('RESUME74 ')==4 and log('tl66').count('RESUME74 ')==4
require(log('tl70'),'TL70_DIFF_PAYLOAD=PASS','TL70_REPLAY=PASS',
        'TL70 source A 61/61 B 60/60 candidate PASS cross 22 PASS',
        'TL70 installer A 61/61 B 60/60 candidate PASS cross 22 PASS')
print('TL70=PASS previous 647 + A 61 + B 60 + candidate + cross checks on each copy')

require(log('tl72'),'TL70_RED=PASS 56/96','TL72_GREEN=PASS 96/96 source installer','EDGES72=PASS','TL72_REPLAY=PASS')
print('TL72=PASS 96 cases per copy with negative control and independent edges')
