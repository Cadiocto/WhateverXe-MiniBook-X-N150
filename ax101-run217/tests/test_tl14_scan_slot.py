#!/usr/bin/env python3
"""Extract exact candidate functions; model notification ordering, not firmware/hardware.
Usage: python3 test_tl14_scan_slot.py /path/to/generated/if_iwx_illumos.c
Requires host C compiler. Exit 1 = a new request was submitted with old UID 0 outstanding.
"""
import pathlib, re, subprocess, sys, tempfile
source=pathlib.Path(sys.argv[1]).read_text()
def extract(name):
    m=re.search(r'(?m)^(?:static )?(?:int|void)\n'+name+r'\([^;]*?\)\n\{',source,re.S)
    if not m: raise ValueError(name)
    i=m.end(); depth=1
    while depth:
        c=source[i]; depth+=(c=='{')-(c=='}'); i+=1
    return source[m.start():i]
pre=r'''
#include <stdio.h>
#include <errno.h>
#include <string.h>
#define IWX_FLAG_SCANNING 1
#define IWX_FLAG_BGSCAN 2
#define IEEE80211_S_SCAN 1
#define IEEE80211_S_RUN 4
#define IEEE80211_MODE_AUTO 0
#define IFM_AUTO 0
#define IFM_MODE(x) (x)
#define IC2IFP(x) (&((x)->ic_if))
#define IFF_DEBUG 0
#define LINK_STATE_DOWN 0
#define IWX_SCAN_OFFLOAD_COMPLETED 1
#define DEVNAME(sc) "test"
struct ifnet { int if_flags; char *if_xname; };
struct media_cur { int ifm_media; };
struct media { struct media_cur *ifm_cur; };
struct ieee80211com {struct ifnet ic_if; struct media ic_media; int ic_state; void *ic_bss;};
enum ax217_state { AX_IDLE, AX_BUSY, AX_READY, AX_FAILED, AX_DRAIN };
struct ax217_cache {int state,foreground,disabled,count;};
struct iwx_softc {struct ieee80211com sc_ic; int sc_flags; struct ax217_cache ax217;};
static const char *ieee80211_state_name[]={"INIT","SCAN","AUTH","ASSOC","RUN"};
static int submitted,aborts,ended;
int iwx_initiate_scan(struct iwx_softc *s,int bg){(void)s;(void)bg;submitted++;return 0;}
int iwx_umac_scan_abort(struct iwx_softc *s){(void)s;aborts++;return 0;} /* ACK, final notification deliberately pending */
void ieee80211_setmode(struct ieee80211com *s,int x){(void)s;(void)x;}
void ieee80211_set_link_state(struct ieee80211com *s,int x){(void)s;(void)x;}
void ieee80211_node_cleanup(struct ieee80211com *s,void *n){(void)s;(void)n;}
void wakeup(void *p){(void)p;}
void ieee80211_end_scan(struct ifnet *p){(void)p;ended++;}
'''
post=r'''
static int scenario(int bg){
 struct media_cur mc={0};
 struct iwx_softc s={0};
 s.sc_ic.ic_media.ifm_cur=&mc;
 s.sc_ic.ic_state=bg?IEEE80211_S_RUN:IEEE80211_S_SCAN;
 s.ax217.foreground=1; /* prior request has been submitted, final is outstanding */
 s.sc_flags=bg?IWX_FLAG_BGSCAN:IWX_FLAG_SCANNING;
 submitted=aborts=ended=0;
 if(!bg) iwx_endscan(&s); /* iteration-complete dispatch: schedules next scan before final */
 int rc=iwx_scan(&s); /* next scan or recovery from legacy background scan */
 int overlap=submitted>0;
 printf("%s: rc=%d new_submit=%d abort_ACKs=%d prior_final_pending=1 %s\n",bg?"LEGACY_BG_ABORT":"FOREGROUND_ITERATION",rc,submitted,aborts,overlap?"FAIL":"PASS");
 if(overlap){
  printf("  before old final: foreground=%d flags=%d\n",s.ax217.foreground,s.sc_flags);
  /* identical dispatcher logic for IWX_SCAN_COMPLETE_UMAC */
  if(!ax217_complete(&s.ax217,1,0,IWX_SCAN_OFFLOAD_COMPLETED,s.sc_ic.ic_state==IEEE80211_S_RUN)) iwx_endscan(&s);
  printf("  after old final: foreground=%d flags=%d end_calls=%d\n",s.ax217.foreground,s.sc_flags,ended);
 }
 return overlap;
}
int main(void){int a=scenario(0),b=scenario(1);return a||b;}
'''
with tempfile.TemporaryDirectory() as td:
    p=pathlib.Path(td)
    body='\n\n'.join(extract(n) for n in ('ax217_complete','iwx_scan_abort','iwx_endscan','iwx_scan'))
    (p/'repro.c').write_text(pre+body+post)
    subprocess.run(['cc','-std=c11','-Wall','-Wextra',str(p/'repro.c'),'-o',str(p/'repro')],check=True)
    sys.exit(subprocess.run([str(p/'repro')]).returncode)
