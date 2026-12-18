"""Host-only cross-layer TL14 tests. Run via replay.sh on the regenerated sources.
Exercise production net80211 scan and join logic with synthetic BSS selection,
auth response, register access and scheduling. No firmware or radio is emulated.
"""
from pathlib import Path
import tempfile
import subprocess
import sys
import os

root, src = map(Path, sys.argv[1:])
# Share only the fixture constructor with the candidate. Keep all C functions
# under test unchanged, including the actual RX cases, net80211 and scan glue.
harness = root / 'tests/tl14.py'
ns = {'sys': sys}
sys.argv = [str(harness), str(src)]
exec(compile(harness.read_text().split('with tempfile.TemporaryDirectory() as td:')[0],
             str(harness), 'exec'), ns)
program = ns['program'].split('int main(void)')[0]
ns['c'] += '\n' + (src / 'src/ports/wifi/net80211/orig/ieee80211_node.c').read_text()
fn = ns['functions']
program = program[:program.index('static void ieee80211_end_scan')] + (
    'void ieee80211_end_scan(struct ifnet *);\n') + program[program.index(
    fn('ax217_complete')):]
program = program.replace('struct ieee80211com {', r'''
enum ieee80211_phymode { IEEE80211_MODE_AUTO, IEEE80211_MODE_11N, IEEE80211_MODE_11AC };
struct ieee80211_channel { unsigned ic_flags; };
struct ieee80211_node {
 struct ieee80211_channel *ni_chan;
 int ni_esslen,ni_assoc_fail,ni_rsncipher,ni_flags,ni_refcnt;
 unsigned char ni_macaddr[6],ni_essid[32];
 void *ni_unref_arg,*ni_unref_cb;
 size_t ni_unref_arg_size;
};
struct ieee80211_node_switch_bss_arg { unsigned char cur_macaddr[6],sel_macaddr[6]; };
struct ieee80211com {''').replace(' int ic_flags;',r'''
 int ic_flags,ic_opmode,ic_caps,ic_xflags,ic_bgscan_fail,ic_des_esslen;
 uint8_t ic_des_essid[32],ic_scan_count;
 struct {int is_scan_active;} ic_stats;
 enum ieee80211_phymode ic_curmode;
 struct ieee80211_channel ic_channels[4],*ic_ibss_chan;
 unsigned ic_chan_scan;
 struct ieee80211_node *ic_bss;
 int (*ic_node_checkrssi)(struct ieee80211com *,struct ieee80211_node *);
 void (*ic_node_copy)(struct ieee80211com *,struct ieee80211_node *,struct ieee80211_node *);
 void (*ic_bgscan_done)(struct ieee80211com *,struct ieee80211_node_switch_bss_arg *,size_t);
''').replace(' int ns_arg,',r'''
 struct { int sku_cap_11n_enable,sku_cap_11ac_enable; } sc_nvm;
 int sc_task_refs_live;
 int ns_arg,''')
# Replace only the test adapter for OFF with the real control/ioctl/stop chain.
program = program.replace('struct ifnet {','struct ifnet { int if_timer;').replace(
    'struct iwx_softc {',r'''
struct iwx_tx_data { int cmd_state,cmd_error,cmd_waiter,cmd_want_resp; };
struct iwx_rxba_data { int session_timer; };
struct iwx_node {struct ieee80211_node ni; void *in_phyctxt; int in_flags; unsigned char in_macaddr[6];};
struct iwx_softc {
 int sc_rx_ba_sessions,sc_tx_timer[4],aggqid[4],sc_attach_state,sc_hw_may_dma,sc_sh;
 struct {int r_refs;} task_refs;
 struct {int start_tidmask,stop_tidmask;} ba_rx,ba_tx;
 struct {int fw_status;} sc_fw;
 struct iwx_rxba_data sc_rxba_data[4];
 struct {struct iwx_tx_data data[4];} txq[1];
 void *bgscan_unref_arg,*sc_cmd_resp_pkt[4];
 int bgscan_unref_arg_size,sc_cmd_resp_len[4];
''').replace(' int ic_flags,ic_opmode,',' unsigned char ic_des_bssid[6]; int ic_flags,ic_opmode,')
program = program.replace('#define ax216_control(s,a,b,c) stop_model(s)',
                          'int ax216_control(void *,const uint8_t *,int,const uint8_t *);')
program += r'''
#define IEEE80211_STA_ONLY
#define IEEE80211_F_ASCAN 2
#define IEEE80211_F_RSNON 4
#define IEEE80211_F_WEPON 8
#define IEEE80211_F_TX_MGMT_ONLY 16
#define IEEE80211_M_STA 1
#define IEEE80211_M_MONITOR 2
#define IEEE80211_CHAN_MAX 3
#define IEEE80211_CHAN_PASSIVE 1
#define IEEE80211_C_SCANALLBAND 1
#define IEEE80211_BGSCAN_FAIL_MAX 32
#define IEEE80211_NODE_VHT 1
#define IEEE80211_NODE_HT 2
#define IEEE80211_CIPHER_USEGROUP 0
#define IEEE80211_FC0_SUBTYPE_AUTH 1
#define IEEE80211_FC0_SUBTYPE_DEAUTH 2
#define IEEE80211_ADDR_EQ(x,y) (memcmp(x,y,6)==0)
#define IEEE80211_ADDR_COPY(x,y) memcpy(x,y,6)
#define ieee80211_new_state iwx_newstate
#define ieee80211_iterate_nodes(...) ((void)0)
#define ieee80211_fix_rate(...) ((void)0)
#define ieee80211_choose_rsnparams(...) ((void)0)
#define ieee80211_node_newstate(...) ((void)0)
#define ieee80211_clean_inactive_nodes(...) ((void)0)
#define ieee80211_node_abg_mode(i,n) IEEE80211_MODE_AUTO
#define ieee80211_node_tx_flushed(...) ((void)0)
#define ieee80211_node_tx_flushed_cb NULL
#define timeout_del(...) ((void)0)
#define ieee80211_reset_scan(p) (ic->ic_chan_scan=15)
#define ieee80211_next_mode(p) IEEE80211_MODE_AUTO
#define ieee80211_chan2ieee(i,c) ((int)((c)-(i)->ic_channels))
#undef isset
#define isset(a,b) ((a)&(1u<<(b)))
#define clrbit(a,b) ((a)&=~(1u<<(b)))
#define RBT_MIN(t,x) (visible?&ap:NULL)
#define ieee80211_switch_ess(ic) (++selections)
#define ieee80211_node_choose_bss(i,b,p) (*(p)=&ap,&ap)
#define malloc(...) NULL
#define rw_assert_wrlock(...) ((void)0)
#define iwx_preinit(x) 0
#define iwx_start_hw(x) 0
#define iwx_init_hw(x) 0
#define iwx_stop_device(x) 0
#define iwx_setup_ht_rates(x) ((void)0)
#define iwx_setup_vht_rates(x) ((void)0)
#define KASSERT(x) ((void)0)
#define refcnt_init(x) ((void)0)
#define ifq_clr_oactive(x) ((void)0)
#define IFF_UP 4
struct iwm_il_node { int dummy; };
#define iwm_il_nodes(sc,n,max) (visible?1:0)
static int visible,fast_final,stall,init_waits,scan_waits,selections,copied;
static struct ieee80211_node ap;
static struct iwx_node driver_node;
#define bss driver_node.ni
static void *ieee80211_node_tx_flushed;
static void copy_node(struct ieee80211com *i,struct ieee80211_node *n,struct ieee80211_node *a){
 assert(a==&ap && i->ic_state==IEEE80211_S_SCAN && !q->foreground && !q->published);
 copied++;*n=*a;
}
void ieee80211_next_scan(struct ifnet *);
static int step_irq(const char *tag){
 if(!strcmp(tag,"iwxinit")){
  assert(++init_waits==1);iwx_newstate_task(s);
  if(fast_final && visible) iwx_newstate_task(s);
 } else {
  assert(!strcmp(tag,"iwxscan"));scan_waits++;
  assert(q->foreground && q->published && !copied);
  rx(s,2,q->wire_uid,1,0);
  assert(q->foreground && !ic->ic_scan_count && !copied);
  if(!stall){
   final_irq(s,1);
   if(visible) iwx_newstate_task(s);
  }
 }
 return 0;
}
#undef tsleep_nsec
#define tsleep_nsec(ptr,p,tag,d) step_irq(tag)
''' + (ns['base'] / 'iwx_scan_wait.h').read_text() + '\n'
program += r'''
#include <sys/types.h>
#define IWX_FLAG_PHY_ACTIVE 32
#define IWX_FLAG_MAC_ACTIVE 64
#define IWX_FLAG_BINDING_ACTIVE 128
#define IWX_FLAG_TXFLUSH 256
#define IWX_FLAG_STA_ACTIVE 512
#define IWX_FLAG_TE_ACTIVE 1024
#define IWX_DQA_CMD_QUEUE 0
#define IWX_ATTACH_RWL 1
#define IWX_ATTACH_TIMEOUTS 2
#define IWX_ATTACH_IEEE80211 4
#define IWX_ATTACH_IF 8
#define IWX_CMD_SLOT_FREE 0
#define IWX_CMD_SLOT_FAILED 2
#define IEEE80211_NODE_MFP 16
#define IEEE80211_F_PMGTON 32
#define IEEE80211_F_DESBSSID 64
#define IEEE80211_F_AUTO_JOIN 128
#define nitems(a) (sizeof(a)/sizeof((a)[0]))
#define iwx_clear_reorder_buffer(...) ((void)0)
static unsigned char etheranyaddr[6];
#define splassert(...) ((void)0)
#define task_del(...) 0
#define refcnt_finalize(...) (sc->task_refs.r_refs=0)
#define iwx_mfp_leave(...) ((void)0)
#define free(...) ((void)0)
#define SIOCSIFFLAGS 13
#define SIOCSIFADDR 14
#define SIOCS80211POWER 15
#define IWX_FW_STATUS_NONE 0
#define ieee80211_ioctl(...) EINVAL
#define iwx_set_pslevel(...) EINVAL
#define rw_enter(...) 0
#define rw_enter_write(...) ((void)0)
#define rw_exit(...) ((void)0)
#define timeout_wait(...) ((void)0)
#define iwx_il_drain_tasks(...) ((void)0)
#define iwx_il_wait_tasks(...) ((void)0)
#define iwx_disable_interrupts(...) ((void)0)
#define ieee80211_ifdetach(...) ((void)0)
#define n80211_giant_enter() ((void)0)
#define n80211_giant_exit() ((void)0)
#define iwm_il_set_essid(...) 0
static int stops;
static int hardware_stop(struct iwx_softc *sc) {
 assert(sc->sc_flags&IWX_FLAG_SHUTDOWN);
 assert(!sc->task_refs.r_refs && !sc->sc_task_refs_live);
 assert(sc->ax217.published || !(ic->ic_if.if_flags&IFF_RUNNING));
 struct ax217_cache old=sc->ax217;
 final_irq(sc,1);
 assert(!memcmp(&old,&sc->ax217,sizeof(old)));
 assert(ax217_request(sc,0)==ENXIO);
 stops++;
 return stop_err;
}
#undef iwx_stop_device
#define iwx_stop_device(sc) hardware_stop(sc)
int iwx_stop(struct ifnet *);
int iwx_ioctl(struct ifnet *, u_long, caddr_t);
#undef iwx_stop
#undef iwx_ioctl
#undef ax216_control
'''
program += fn('ax219_clear ieee80211_begin_scan ieee80211_next_scan ieee80211_node_join_bss ieee80211_end_scan ax220_held iwx_init iwx_stop iwx_ioctl ax216_control iwx_il_quiesce_softc iwm_il_scan')
program += r'''
int main(void){
 int count;
 for(int k=0;k<2000;k++){
  reset_model(IEEE80211_S_INIT);
  fast_final=early=(k&1);visible=(k>>1)&1;stall=k>=1900;
  if(stall) early=fast_final=0;
  init_waits=scan_waits=copied=selections=0;
  memset(&bss,0,sizeof(bss));memset(&ap,0,sizeof(ap));
  bss.ni_chan=&ic->ic_channels[0];ap.ni_chan=&ic->ic_channels[1];
  ap.ni_macaddr[5]=12;
  ic->ic_bss=&bss;ic->ic_chan_scan=15;ic->ic_node_copy=copy_node;
  ic->ic_opmode=IEEE80211_M_STA;ic->ic_caps=IEEE80211_C_SCANALLBAND;
  ic->ic_if.if_flags=0;ic->ic_scan_count=88;
  int rc=iwm_il_scan(s,NULL,1,&count);
  assert(init_waits==1 && !resets && requests==1 && !aborts && links_down==1);
  if(stall){
   assert(rc==ETIMEDOUT && !count && scan_waits==100);
   assert(q->published && q->foreground && !ic->ic_scan_count);
   state(IEEE80211_S_SCAN);assert(requests==1 && !resets);
   final_irq(s,1);
   assert(!q->published && !q->foreground);
   continue;
  }
  assert(!rc && count==visible && scan_waits==!fast_final);
  assert(!q->published && !q->foreground);
  if(!visible){
   assert(ic->ic_scan_count==1 && !copied && !selections && !auths);
   assert(s->ns_nstate==IEEE80211_S_SCAN);
   visible=1;early=0;iwx_newstate_task(s);
   assert(requests==2 && q->wire_uid==1 && q->published);
   rx(s,1,0,1,0);rx(s,2,1,1,0);
   assert(!copied && !selections && q->published);
   final_irq(s,1);iwx_newstate_task(s);
  }
  assert(copied==1 && selections==1 && auths==1 && !resets && !loss);
  assert(ic->ic_state==IEEE80211_S_AUTH && ic->ic_bss->ni_macaddr[5]==12);
  state(IEEE80211_S_ASSOC);state(IEEE80211_S_RUN);
  assert(!resets && !loss && ic->ic_state==IEEE80211_S_RUN);
  assert(!ax217_request(s,0));noise();final_irq(s,1);
  assert(q->state==AX_READY && !resets && !loss && copied==1);
 }
 puts("TL14_STACK=PASS 950 direct BSS, 950 empty then BSS, 100 missing final then late delivery");
 for(int mode=0;mode<3;mode++) for(int detach=0;detach<3;detach++) for(int fail=0;fail<2;fail++){
  int running,rc;
  reset_model(IEEE80211_S_RUN);
  stops=0;ic->ic_bss=&bss;ic->ic_opmode=IEEE80211_M_STA;
  ic->ic_if.if_flags=IFF_UP|IFF_RUNNING;
  s->sc_attach_state=15;s->sc_task_refs_live=1;s->task_refs.r_refs=1;
  s->txq[0].data[0].cmd_state=1;s->txq[0].data[0].cmd_waiter=1;
  if(mode==0) assert(!iwx_scan(s));
  if(mode==1){assert(!iwx_bgscan(ic));ic->ic_flags|=IEEE80211_F_BGSCAN;}
  if(mode==2){assert(!ax217_request(s,0));assert(!ax217_request(s,1));}
  assert(q->published);
  if(fail) stop_err=EIO;
  if(detach){
   rc=iwx_il_quiesce_softc(s,detach==2,&running);
   assert(running && (s->sc_flags&IWX_FLAG_DETACHING));
  } else {
   rc=ax217_request(s,2);
   assert(q->disabled && !q->transition);
  }
  assert(stops==1 && rc==stop_err && !resets && !loss);
  final_irq(s,1);
  if(fail){
   assert((s->sc_flags&IWX_FLAG_SHUTDOWN) && q->published && s->sc_dma_error==EIO);
   assert(s->sc_generation==0 && s->txq[0].data[0].cmd_state==1);
   assert(ax217_request(s,3)==ENXIO);
  }else{
   assert(!q->published && !q->foreground && q->state==AX_IDLE);
   assert(!ic->ic_flags && ic->ic_state==IEEE80211_S_INIT);
   assert(s->sc_generation==1 && s->txq[0].data[0].cmd_state==IWX_CMD_SLOT_FAILED);
   assert(s->txq[0].data[0].cmd_error==ENXIO && ic->ic_if.if_flags==(detach?IFF_UP:0));
   if(!detach){
    assert(iwx_scan(s)==ENETDOWN && !ax217_request(s,3) && requests==1);
    assert(!iwx_scan(s) && q->wire_uid==1);
    rx(s,1,0,1,0);assert(q->foreground && q->published);
   } else assert(ax217_request(s,3)==ENXIO);
  }
 }
 puts("TL14_STOP=PASS 18 real stop/ioctl, OFF, reversible/final detach cases, simulated hardware stop");
 return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
    source = Path(td) / 'stack.c'
    exe = Path(td) / 'stack'
    source.write_text(program)
    subprocess.run(['gcc', '-std=gnu11', '-O1', '-no-pie', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', str(source), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True, env=dict(os.environ, ASAN_OPTIONS='detect_leaks=0'))

# Exercise the installed dispatch hook as well as the original low-level
# transition harness above. Each blank WL_SCAN must park and resume with
# exactly one new UID even when the previous final arrived before the ACK.
park=program[:program.index('int main(void)')]
park=park.replace('ni_macaddr[6],ni_essid', 'ni_macaddr[6],ni_bssid[6],ni_essid')
park=park.replace('#define ieee80211_new_state iwx_newstate','#define ieee80211_new_state ax219_next')
park=park.replace(fn('ax219_clear'),fn('ax219_clear ax219_next'))
park=park.replace('assert(!strcmp(tag,"iwxscan"));scan_waits++;',
    'assert(!strcmp(tag,"iwxscan"));scan_waits++; if (!q->published) iwx_newstate_task(s);')
park+=r'''
int main(void){
 int count;
 for(int k=0;k<200;k++){
  reset_model(IEEE80211_S_INIT);
  visible=stall=init_waits=scan_waits=selections=copied=0;
  memset(&bss,0,sizeof(bss));
  bss.ni_chan=&ic->ic_channels[0];ic->ic_bss=&bss;
  ic->ic_opmode=IEEE80211_M_STA;ic->ic_caps=IEEE80211_C_SCANALLBAND;
  ic->ic_if.if_flags=0;
  for(int i=0;i<32;i++){
   early=fast_final=i==0 && (k&1);
   ic->ic_chan_scan=15;
   assert(!iwm_il_scan(s,NULL,1,&count));
   assert(count==0 && !q->published && !q->foreground && q->parked);
   assert(q->passes==i+1 && q->wire_uid==(i%4) && requests==i+1 && !resets);
   noise();
  }
 }
 puts("RC3_PARK=PASS 6400 real WL_SCAN dispatch, early and late final, no implicit rediscovery");
}
'''
with tempfile.TemporaryDirectory() as td:
    source=Path(td)/'park.c'
    exe=Path(td)/'park'
    source.write_text(park)
    subprocess.run(['gcc','-std=gnu11','-O1','-no-pie','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all',str(source),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
