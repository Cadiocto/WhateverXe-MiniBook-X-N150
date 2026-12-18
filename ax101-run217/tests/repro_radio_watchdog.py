"""Reproduce the two deliberately unhandled fallback branches from RC2's production driver.
Run: python3 repro_radio_watchdog.py <guest-artifacts-dir>
No real hardware, no privileged operations.
"""
from pathlib import Path
import tempfile,subprocess,sys,os
base=Path(sys.argv[1])
c=(base/'run106-generated-iwx-source.c').read_text()
h=(base/'run106-generated-iwxvar.h').read_text()
src=r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
'''+h[h.index('#define AX217_NAP'):h.index('struct iwx_softc {')]+r'''
struct ieee80211com {int ic_state,ic_bss,ic_mgt_timer;};
struct iwx_softc {struct ieee80211com sc_ic; struct ax217_cache ax217;
 unsigned sc_flags,ax218_deadline;};
enum {IEEE80211_S_SCAN,IEEE80211_S_RUN,IWX_FLAG_DETACHING=1,IWX_FLAG_SHUTDOWN=2,IWX_FLAG_HW_ERR=4};
static uint64_t clock_ns;
static int reject,loss,arms;
#define gethrtime() clock_ns
#define IEEE80211_SEND_MGMT(...) (reject)
#define ieee80211_new_state(i,s,a) do{loss++;(i)->ic_state=(s);}while(0)
#define timeout_add_msec(t,n) do{assert((n)==500);arms++;}while(0)
'''+c[c.index('static void\nax218_rx('):c.index('static int\nax217_psk(')]+r'''
#define S 1000000000ULL
int main(void){
 uint8_t f[36]={0x80},ap[6]={2,1,1,1,1,1};
 uint8_t data[24]={8,2};
 memcpy(f+10,ap,6);memcpy(f+16,ap,6);memcpy(data+10,ap,6);
 struct iwx_softc sc={{1,1,0}};
 struct ax217_cache *p=&sc.ax217;
 p->started=clock_ns=S;
 ax218_rx(p,f,36,36,ap,S);
 ax218_rx(p,data,24,36,ap,2*S);
 for(clock_ns=3*S;clock_ns<=180*S;clock_ns+=S/2)ax218_tick(&sc);
 printf("no firmware BMISS, one beacon + validated data, then silence: state=%d probes=%u losses=%u\n",sc.sc_ic.ic_state,p->probes,p->losses);
 assert(sc.sc_ic.ic_state==IEEE80211_S_RUN && !p->probes && !p->losses);
 memset(&sc,0,sizeof(sc));sc.sc_ic.ic_state=IEEE80211_S_RUN; sc.sc_ic.ic_bss=1;
 p->started=S;p->suspect=1;reject=1;
 for(clock_ns=3*S;clock_ns<=180*S;clock_ns+=S/2)ax218_tick(&sc);
 printf("BMISS present, permanent probe enqueue failure: state=%d probes=%u losses=%u\n",sc.sc_ic.ic_state,p->probes,p->losses);
 assert(sc.sc_ic.ic_state==IEEE80211_S_RUN && !p->probes && !p->losses);
 puts("RC2_WATCHDOG_UNBOUNDED_BRANCHES=REPRODUCED (model only)");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'r.c').write_text(src)
 subprocess.run(['gcc','-std=gnu11','-O1','-no-pie','-fsanitize=address,undefined',str(p/'r.c'),'-o',str(p/'r')],check=True)
 subprocess.run([str(p/'r')],check=True,env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0"))
