"""Radio clock and RX acceptance from the shipped C. Device/time boundaries stubbed."""
from pathlib import Path
import os, subprocess, sys, tempfile
base = Path(sys.argv[1]) / 'src/ports/wifi/iwx/build'
h = (base/'dev/pci/if_iwxvar.h').read_text()
c = (base/'if_iwx_illumos.c').read_text()
program = r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
''' + h[h.index('#define AX217_NAP'):h.index('struct iwx_softc {')] + r'''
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
''' + c[c.index('static void\nax218_rx('):c.index('static int\nax217_psk(')] + r'''
#define S 1000000000ULL
int main(void){
 uint8_t f[36]={0x80},ap[6]={2,1,1,1,1,1},alt[6]={4};
 memcpy(f+10,ap,6);memcpy(f+16,ap,6);
 for(int k=0;k<20000;k++){
  struct iwx_softc sc={{1,1,2}};struct ax217_cache *c=&sc.ax217;
  c->started=clock_ns=S;loss=arms=0;
  ax218_rx(c,f,35,1,ap,S);ax218_rx(c,f,36,1,alt,S);
  assert(!c->heard && !c->last_rx);
  assert(!ax218_due(c,6*S));
  if(k%2)c->suspect=1;
  else for(int i=0;i<3;i++)ax218_rx(c,f,36,36,ap,S);
  clock_ns=2*S;ax218_tick(&sc);assert(!c->probes);
  clock_ns=3*S;reject=1;ax218_tick(&sc);assert(!c->probes);
  clock_ns=4*S;reject=0;ax218_tick(&sc);assert(c->attempts==1);
  ax218_rx(c,f,36,36,ap,4*S);
  assert(!c->attempts && !c->suspect);
  uint8_t d[24]={8,2};memcpy(d+10,ap,6);
  ax218_rx(c,d,24,36,ap,5*S);assert(c->last_rx==5*S);
  d[1]=1;ax218_rx(c,d,24,36,ap,6*S);assert(c->last_rx==5*S);
  for(int i=0;i<3;i++)ax218_rx(c,f,36,36,ap,6*S);
  c->published=1;clock_ns=7*S;ax218_tick(&sc);
  clock_ns=19*S;ax218_tick(&sc);assert(!loss && c->published);
  if(k%3){c->published=0;ax218_tick(&sc);assert(!c->attempts);}
  clock_ns=24*S;ax218_tick(&sc);assert(c->attempts==1);
  clock_ns=25*S;ax218_tick(&sc);assert(c->attempts==2 && !loss);
  int held=arms;
  clock_ns=26*S;
  for(sc.sc_flags=1;sc.sc_flags<=4;sc.sc_flags<<=1)ax218_tick(&sc);
  sc.sc_flags=0;c->disabled=1;ax218_tick(&sc);c->disabled=0;
  c->leaving=1;ax218_tick(&sc);c->leaving=0;
  assert(arms==held && !loss);
  ax218_tick(&sc);ax218_tick(&sc);
  assert(loss==1 && c->losses==1 && arms==held && c->published==(k%3==0));
 }
 puts("RC2_RADIO=PASS");
 return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
    src = Path(td)/'clock.c'
    exe = Path(td)/'clock'
    src.write_text(program)
    cmd = (['/usr/gcc/14/bin/gcc'] if sys.platform.startswith('sunos') else
           ['gcc', '-no-pie', '-fsanitize=address,undefined', '-fno-sanitize-recover=all'])
    subprocess.run(cmd + ['-std=gnu11', '-O1', str(src), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], env=dict(os.environ, ASAN_OPTIONS='detect_leaks=0'), check=True)
