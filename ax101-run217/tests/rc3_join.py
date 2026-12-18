"""Real driver transition, management timeout and admission policy. No real IRQ."""
from pathlib import Path
import tempfile,subprocess,sys,os
root=Path(sys.argv[1])/'src/ports/wifi/iwx'
c=(root/'build/if_iwx_illumos.c').read_text()
h=(root/'build/dev/pci/if_iwxvar.h').read_text()
g=(root/'iwx_glue.c').read_text()
assert 'ic->ic_newstate = ax219_next;' in c and 'ax218_deadline, ax219_clock,' in c
assert 'sc->sc_newstate(ic, nstate, arg);\n\t\t\tax219_arm(sc);' in c
assert 'sc->ax217.parked = sc->ax217.open_once = 0;' in c
assert g.count('sc->ax217.open_once = 1;')==1
pre=r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <errno.h>
#define IWX_FLAG_DETACHING 1
#define IWX_FLAG_SHUTDOWN 2
#define IWX_FLAG_HW_ERR 4
#define IWX_FLAG_SCANNING 8
#define IWX_FLAG_BGSCAN 16
#define IEEE80211_F_AUTO_JOIN 1
#define IEEE80211_F_DESBSSID 2
#define IEEE80211_F_RSNON 4
#define IEEE80211_M_STA 0
#define IEEE80211_TRANS_WAIT 5
#define IEEE80211_FC0_SUBTYPE_AUTH 11
#define IEEE80211_FC0_SUBTYPE_ASSOC_REQ 0
#define IC2IFP(i) (&(i)->ic_if)
enum ieee80211_state {IEEE80211_S_INIT, IEEE80211_S_SCAN, IEEE80211_S_AUTH,
 IEEE80211_S_ASSOC, IEEE80211_S_RUN};
struct node { unsigned char ni_bssid[6]; };
struct ieee80211com {
 struct {void *if_softc;} ic_if;
 struct node *ic_bss;
 enum ieee80211_state ic_state;
 unsigned ic_mgt_timer,ic_flags,ic_opmode,ic_des_esslen,ic_scan_count;
 unsigned char ic_des_bssid[6];
};
'''+h[h.index('#define AX217_NAP'):h.index('struct iwx_softc {')]+r'''
struct iwx_softc {struct ieee80211com sc_ic;struct ax217_cache ax217;
 unsigned sc_flags,ax218_deadline;enum ieee80211_state ns_nstate;};
static unsigned reject,auths,assocs,radio,wakes,schedule;
#define gethrtime() 9876ULL
#define timeout_del(t) (*(t)=0)
#define timeout_add_msec(t,n) (*(t)=n)
#define ax218_tick(x) (++radio)
#define wakeup(x) (++wakes)
#define ieee80211_new_state(i,n,a) ax219_next(i,n,a)
static int ax219_next(struct ieee80211com*,enum ieee80211_state,int);
static int iwx_newstate(struct ieee80211com *ic,enum ieee80211_state st,int arg){
 struct iwx_softc *s=ic->ic_if.if_softc;s->ns_nstate=st;schedule++;return 0;}
static int send_test(int st,int arg){
 if(st==11){assert(arg==1);auths++;}else{assert(st==0&&arg==0);assocs++;}
 return reject;
}
#define IEEE80211_SEND_MGMT(i,b,t,a) send_test(t,a)
'''+c[c.index('static void\nax219_clock('):c.index('void\niwx_newstate_task(')]
main=r'''
int main(void){
 struct iwx_softc s;struct node node={{2}};
 struct ieee80211com *ic=&s.sc_ic;
 for(int k=0;k<20000;k++){
  memset(&s,0,sizeof(s));ic->ic_if.if_softc=&s;ic->ic_bss=&node;
  ic->ic_flags=2;ic->ic_des_bssid[0]=2;ic->ic_des_esslen=1;
  ic->ic_state=IEEE80211_S_SCAN;ic->ic_scan_count=1;
  assert(ax219_next(ic,IEEE80211_S_AUTH,0)==EACCES);
  s.ax217.open_once=1;ic->ic_des_bssid[0]=4;
  assert(ax219_next(ic,IEEE80211_S_AUTH,0)==EACCES);
  ic->ic_des_bssid[0]=2;assert(!ax219_next(ic,IEEE80211_S_AUTH,0));
  ic->ic_state=IEEE80211_S_RUN;
  assert(!ax219_next(ic,(enum ieee80211_state)(1+k%3),0));
  assert(s.ns_nstate==IEEE80211_S_SCAN && !s.ax217.open_once && !ic->ic_des_esslen);
  ic->ic_state=IEEE80211_S_SCAN;
  assert(ax219_next(ic,IEEE80211_S_AUTH,0)==EACCES);
  unsigned prev=schedule;
  assert(!ax219_next(ic,IEEE80211_S_SCAN,0));
  assert(s.ax217.parked && schedule==prev);
  s.ax217.parked=0;s.ax217.published=1;s.ax217.pass_start=73;
  ax219_next(ic,IEEE80211_S_SCAN,0);
  assert(!s.ax217.parked && s.ax217.published && s.ax217.pass_start==73);
  s.ax217.published=0;ic->ic_des_esslen=4;ic->ic_flags=6;
  ax219_next(ic,IEEE80211_S_SCAN,0);assert(!s.ax217.parked && s.ax217.pass_start==9876);
  ic->ic_scan_count=2;
  ax219_next(ic,IEEE80211_S_SCAN,0);assert(s.ax217.parked && !ic->ic_des_esslen);
  s.ax217.parked=0;ic->ic_des_esslen=4;
  auths=assocs=0;reject=k%2;
  for(int j=2;j<=3;j++){
   s.ns_nstate=ic->ic_state=(enum ieee80211_state)j;
   ax219_arm(&s);ic->ic_mgt_timer=5;
   assert(s.ax218_deadline==1000);
   for(int i=0;i<4;i++){ax219_clock(&s);assert(!s.ax217.mgt_retry);}
   s.sc_flags=2;ax219_clock(&s);s.sc_flags=0;assert(!s.ax217.mgt_retry);
   s.ns_nstate=IEEE80211_S_RUN;ax219_clock(&s);assert(!s.ax217.mgt_retry);
   s.ns_nstate=ic->ic_state;ax219_clock(&s);
   assert(s.ax217.mgt_retry==1 && auths==1 && assocs==(j==3));
   assert(s.ax217.mgt_rejected==(j-1)*reject);
  }
  if(k%2){
   ic->ic_state=IEEE80211_S_RUN;ax219_clock(&s);assert(radio>0);
  }else{
   for(int i=0;i<5;i++)ax219_clock(&s);
   assert(!ic->ic_des_esslen && s.ns_nstate==IEEE80211_S_SCAN && assocs==1);
  }
 }
 puts("RC3_JOIN=PASS 20000 management retries, pending state, stop, scan, open loss");
}
'''
with tempfile.TemporaryDirectory() as td:
    src=Path(td)/'join.c'
    exe=Path(td)/'join'
    src.write_text(pre+main)
    cc=(['/usr/gcc/14/bin/gcc'] if sys.platform.startswith('sunos') else
        ['gcc','-no-pie','-fsanitize=address,undefined','-fno-sanitize-recover=all'])
    subprocess.run(cc+['-std=gnu11','-O1',str(src),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),check=True)
