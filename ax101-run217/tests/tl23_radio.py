"""Independent HOLD counterexamples and conservative recovery on the actual C."""
from pathlib import Path
import tempfile, os, sys, subprocess
b=Path(sys.argv[1])/'src/ports/wifi/iwx/build'
h=(b/'dev/pci/if_iwxvar.h').read_text()
c=(b/'if_iwx_illumos.c').read_text()
extra='probe_reject' in h
pre=r'''
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
'''+h[h.index('#define AX217_NAP'):h.index('struct iwx_softc {')]+r'''
struct iwx_node {unsigned in_id;};
struct ieee80211com {int ic_state;struct iwx_node *ic_bss;int ic_mgt_timer,ic_opmode;unsigned ic_bmissthres;};
struct iwx_rx_data {int unused;};
struct iwx_missed_beacons_notif {uint32_t mac_id,consec_missed_beacons_since_last_rx;};
struct iwx_rx_packet {unsigned len;struct iwx_missed_beacons_notif data[1];};
enum {IEEE80211_M_STA=1};
#define iwx_rx_packet_payload_len(p) ((p)->len)
#define le32toh(v) (v)
struct iwx_softc {struct ieee80211com sc_ic; struct ax217_cache ax217;
 unsigned sc_flags,ax218_deadline;};
enum {IEEE80211_S_SCAN,IEEE80211_S_RUN,IWX_FLAG_DETACHING=1,IWX_FLAG_SHUTDOWN=2,IWX_FLAG_HW_ERR=4};
static uint64_t clock_ns;
static int reject,loss,arms,calls;
#define gethrtime() clock_ns
#define IEEE80211_SEND_MGMT(...) (++calls,reject)
#define ieee80211_new_state(i,s,a) do{loss++;(i)->ic_state=(s);}while(0)
#define timeout_add_msec(t,n) do{assert((n)==500);arms++;}while(0)
'''+c[c.index('static void\nax218_rx('):c.index('static int\nax217_psk(')]
pre+=c[c.index('void\niwx_rx_bmiss('):c.index('int\niwx_binding_cmd(',c.index('void\niwx_rx_bmiss('))]
main=r'''
#define S 1000000000ULL
static uint8_t f[36]={0x80},ap[6]={2,1,1,1,1,1},data[24]={8,2},alt[6]={4};
static struct iwx_softc sc;
static struct ax217_cache *p=&sc.ax217;
static void reset(int mode){
 memset(&sc,0,sizeof(sc));sc.sc_ic.ic_state=1;static struct iwx_node bss={2};
 sc.sc_ic.ic_bss=&bss;sc.sc_ic.ic_opmode=1;sc.sc_ic.ic_bmissthres=4;
 p->started=clock_ns=S;loss=arms=calls=0;reject=0;
 if(mode&1)ax218_rx(p,f,36,36,ap,S);
 if(mode&2)ax218_rx(p,data,24,36,ap,2*S);
 if(mode&4)p->suspect=1;
}
static void tick(int i){clock_ns=i*S/2;ax218_tick(&sc);}
int main(void){
 memcpy(f+10,ap,6);memcpy(f+16,ap,6);memcpy(data+10,ap,6);
 int failures=0;
 for(int k=0;k<2;k++){
  reset(k?4:3);reject=k;
  int when=0;
  for(int i=6;i<=360;i++){tick(i);if(!when && loss)when=i;}
  printf("HOLD case=%d calls=%d probes=%u losses=%u first_ms=%d\n",k,calls,p->probes,p->losses,when*500);
  if(loss!=1||p->losses!=1||when<20||when>32||
     (k?(p->probes!=0||calls<6):(p->probes<3)))failures++;
 }
 fflush(stdout);assert(failures==0);
#ifdef EXTENDED
 reset(0);
 struct iwx_rx_packet m={0,{{2,5}}};
 for(m.len=0;m.len<8;m.len++)iwx_rx_bmiss(&sc,&m,NULL);
 m.data->mac_id=9;iwx_rx_bmiss(&sc,&m,NULL);
 m.data->mac_id=2;m.data->consec_missed_beacons_since_last_rx=4;
 iwx_rx_bmiss(&sc,&m,NULL);
 assert(!p->missed && !p->suspect);
 for(int i=6;i<361;i++)tick(i);
 assert(p->checking==2 && !loss);
 m.data->consec_missed_beacons_since_last_rx=5;
 iwx_rx_bmiss(&sc,&m,NULL);
 assert(p->missed==1 && p->suspect);
 int baseline=calls;
 tick(362);
 assert(!loss && calls==baseline+1);
 iwx_rx_bmiss(&sc,&m,NULL);
 tick(364);assert(!loss && calls==baseline+2);
 ax218_rx(p,f,36,36,ap,183*S);
 tick(368);assert(!loss && !p->suspect);
 puts("TL23_BMISS=PASS");
 for(int k=0;k<5000;k++){
  reset(1+k%3);
  for(int i=6;i<=360;i++){
   reject=(i/2)%2;
   if(i%7==0){
    if(k%2)ax218_rx(p,data,24,36,ap,i*S/2);
    else ax218_rx(p,f,36,36,ap,i*S/2);
   }
   tick(i);assert(!loss);
  }
  reset(4);reject=1;
  for(int i=6;i<21;i++)tick(i);
  assert(!loss && p->probe_reject>=6 && p->checking);
  ax218_rx(p,f,36,36,ap,11*S);assert(!p->checking&&!p->suspect);
  for(int i=22;i<36;i++)tick(i);
  assert(!loss);
  reset(3);
  for(int i=6;i<27;i++)tick(i);
  assert(!loss && calls>=3);
  p->published=1;
  for(int i=27;i<59;i++){tick(i);assert(!loss&&!p->attempts);}
  if(k%2)p->published=0;
  for(int i=59;i<82;i++){reject=(i/2)%2;tick(i);}
  assert(loss==1 && p->published==(k%2==0));
  reset(0);
  for(int i=6;i<360;i++){ax218_rx(p,f,36,36,alt,i*S/2);tick(i);}
  assert(!loss && p->checking==2 && calls>0 && calls<50);
  p->tx_bad=2;
  for(int i=360;i<376;i++)tick(i);
  assert(loss==1);
  reset(4);
  for(int i=6;i<360;i++){
   if(i%3==0)p->tx_ok=i*S/2;
   tick(i);assert(!loss);
  }
  reset(3);
  for(int i=6;i<40;i++){reject=i%6!=0;tick(i);}
  assert(loss==1 && p->probes && p->probe_reject);
 }
 puts("TL23_SAFETY=PASS 5000 idle, mixed failures, silence, TX, off-channel, UID retention");
#endif
 puts("TL23_BOUNDED=PASS");
}
'''
with tempfile.TemporaryDirectory() as td:
    src=Path(td)/'radio.c'
    exe=Path(td)/'radio'
    src.write_text(pre+main)
    cc=(['/usr/gcc/14/bin/gcc'] if sys.platform.startswith('sunos') else
        ['gcc','-no-pie','-fsanitize=address,undefined','-fno-sanitize-recover=all'])
    subprocess.run(cc+(['-DEXTENDED'] if extra else [])+['-std=gnu11','-O1',str(src),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),check=True)
    assert extra
