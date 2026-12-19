"""Legacy background scan, whole production task with isolated net80211 stubs.
The driver assigns aggregation queues in allocation order. Test each ordering.
"""
import os,subprocess,sys,tempfile
from pathlib import Path
src=Path(sys.argv[1])
if src.is_dir():
    src=src/'src/ports/wifi/iwx/build/if_iwx_illumos.c'
raw=src.read_text()
a=raw.index('void\niwx_bgscan_done_task(void *arg)\n{')
body=raw[a:raw.index('\n}',a)+2]
pre=r'''
#include <stdio.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
#define IWX_FIRST_AGG_TX_QUEUE 2
#define IWX_LAST_AGG_TX_QUEUE 9
#define IWX_MAX_TID_COUNT 8
#define IWX_FLAG_SHUTDOWN 1
#define IWX_STATION_ID 0
#define IEEE80211_F_BGSCAN 1
#define IEEE80211_S_RUN 4
#define IEEE80211_F_RSNON 2
#define IEEE80211_NODE_MFP 1
#define IEEE80211_NODE_TXRXPROT 2
#define IEEE80211_NODE_TXMGMTPROT 4
#define IEEE80211_NODE_RXMGMTPROT 8
#define IEEE80211_KEY_GROUP 1
#define IEEE80211_KEY_IGTK 2
#define IEEE80211_CIPHER_CCMP 4
#define IWX_NODE_FLAG_HAVE_GROUP_KEY 1
#define IWX_NODE_FLAG_HAVE_INTEGRITY_GROUP_KEY 2
#define IWX_NODE_FLAG_HAVE_PAIRWISE_KEY 4
#define RSNA_SUPP_INITIALIZE 0
struct ieee80211_key { int k_flags,k_cipher; };
struct ieee80211_node {
  int ni_flags, ni_port_valid, ni_rsn_supp_state, ni_unref_arg_size;
  void *ni_unref_arg;
  struct ieee80211_key ni_pairwise_key;
};
struct iwx_node {struct ieee80211_node in_ni; int in_flags;};
struct ieee80211com {
  struct ieee80211_node *ic_bss;
  int ic_flags,ic_state,ic_def_txkey,ic_igtk_kid;
  void (*ic_delete_key)(struct ieee80211com*,struct ieee80211_node*,struct ieee80211_key*);
  struct ieee80211_key ic_nw_keys[6];
};
struct iwx_softc {
  struct ieee80211com sc_ic;
  int sc_flags,qenablemsk,aggqid[8],bgscan_unref_arg_size,task_refs;
  void *bgscan_unref_arg;
  struct { int tid; } txq[10];
};
static int wrong,switched,called,cleared,reset,failq,released,drops,keys,total;
#define splnet() 0
#define splx(s) assert((s)==0)
#define iwx_flush_sta(sc,n) 0
#define ieee80211_node_tx_ba_clear(ni,tid) (++cleared)
#define iwx_mfp_leave(sc) ((void)0)
#define ieee80211_node_switch_bss(a,b) (++switched)
#define ieee80211_node_tx_stopped(a,b) (++switched)
#define iwx_schedule_init_task(s) (++reset)
#define refcnt_rele_wake(arg) (++released)
#define free(a,b,c) (++drops)
static void delkey(struct ieee80211com *ic,struct ieee80211_node *ni,struct ieee80211_key *key){
  assert(called==8 && cleared==8); keys++;
}
static int iwx_disable_txq(struct iwx_softc *s,int base,int q,int t){
  called++;
  if(q<2 || q>9 || !(s->qenablemsk&(1u<<q)) || s->txq[q].tid!=t || s->aggqid[t]!=q){
    wrong++;return EIO;
  }
  if(q==failq)return EIO;
  s->qenablemsk&=~(1u<<q);
  return 0;
}
'''
post=r'''
static int order[8], mismatches;
static void run(int error){
  struct iwx_softc s={0};
  struct iwx_node peer={0};
  int arg=1;
  s.bgscan_unref_arg=&arg;
  s.bgscan_unref_arg_size=sizeof(arg);
  peer.in_ni.ni_port_valid=1;
  peer.in_ni.ni_flags=(total&1)?IEEE80211_NODE_MFP:0;
  peer.in_flags=IWX_NODE_FLAG_HAVE_PAIRWISE_KEY;
  s.sc_ic.ic_bss=&peer.in_ni;
  s.sc_ic.ic_flags=IEEE80211_F_BGSCAN|IEEE80211_F_RSNON;
  s.sc_ic.ic_delete_key=delkey;
  s.sc_ic.ic_state=IEEE80211_S_RUN;
  for(int t=0;t<8;t++){
    int q=order[t];
    s.aggqid[t]=q;s.txq[q].tid=t;
    s.qenablemsk|=1u<<q;
  }
  wrong=called=switched=cleared=reset=released=drops=keys=failq=0;
  if(error==1)s.txq[order[0]].tid=1;
  if(error==2)s.aggqid[0]=10;
  if(error==3)s.qenablemsk&=~(1u<<order[0]);
  if(error==4)failq=order[3];
  if(error==5)s.sc_flags=IWX_FLAG_SHUTDOWN;
  iwx_bgscan_done_task(&s);
  assert(released==1 && !s.bgscan_unref_arg && !s.bgscan_unref_arg_size);
  if(error){
    assert(!wrong && !switched && !keys && drops==1 && reset==(error!=5));
    assert(called==(error==4?4:0) && cleared==(error==4?3:0));return;
  }
  total++;
  if(wrong){mismatches++;return;}
  assert(called==8 && cleared==8 && !s.qenablemsk && switched==1 && !reset && !drops);
  assert(peer.in_ni.ni_unref_arg==&arg && !peer.in_ni.ni_port_valid && keys==1);
  for(int i=0;i<8;i++)assert(!s.aggqid[i]);
}
static void permute(int t,unsigned mask){
  if(t==8){run(0);return;}
  for(int q=2;q<=9;q++)if(!(mask&(1u<<q))){
    order[t]=q;
    permute(t+1,mask|(1u<<q));
  }
}
int main(void){
  permute(0,0);
  assert(total==40320);
  printf("LEGACY_BGSCAN orders=%d wrong_queue=%d\n",total,mismatches);
  if(mismatches)return mismatches==40319?23:1;
  for(int e=1;e<=5;e++)run(e);
  puts("RC4_BGQUEUE=PASS mapping, invalid TID/QID, disabled, failed disable, shutdown");
  return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'bg.c'
    path.write_text(pre+body+post)
    target=Path(td)/'bg'
    subprocess.run(['gcc','-std=gnu99','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-no-pie',str(path),'-o',str(target)],check=True)
    rc=subprocess.run([target],env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0')).returncode
    if rc!=(23 if '--baseline' in sys.argv else 0):
        raise SystemExit('unexpected result '+str(rc))
    if rc==23:
        print('RC3_BGQUEUE_EXPECTED_FAILURE=PASS')
