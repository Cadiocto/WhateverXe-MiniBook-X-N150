"""Race a real ISR trampoline and the production detach routine. Fake DDI and MAC."""
from pathlib import Path
import tempfile,subprocess,sys
wifi=Path(sys.argv[1])/'src/ports/wifi'
def extract(file,fn,kind='int'):
    s=(wifi/file).read_text()
    i=s.index('\n'+fn+'(')
    return '\n'+kind+' '+s[i+1:s.index('\n}',i)+2]+'\n'
c=r'''
#include <pthread.h>
#include <stdatomic.h>
#include <errno.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <assert.h>
#include <sched.h>
#include <sys/types.h>
typedef unsigned int uint_t;
typedef struct {
 void (*ih_tx_update_fn)(void *);
 void *ih_tx_update_arg,*ih_arg;
 int (*ih_fn)(void *);
 int ih_tx_update_pending;
 atomic_int ih_tx_update_refs;
} handle_t,*pci_intr_handle_t;
struct ifnet {void *if_mac;};
struct iwx_softc {void *sc_ih;int sc_flags;struct {struct ifnet ic_if;} sc_ic;};
struct iwx_il {struct iwx_softc *il_sc;int il_state;void *il_gld,*il_pcih;};
typedef struct iwx_il dev_info_t;
typedef int ddi_detach_cmd_t;
enum {DDI_SUCCESS=0,DDI_FAILURE=1,DDI_DETACH=2,IWX_IL_MAC_REMOVED=3,IWX_IL_FAILED_CLEANUP=4,
 IWX_FLAG_DETACHING=1,IWX_FLAG_SHUTDOWN=2,DDI_INTR_CLAIMED=1,DDI_INTR_UNCLAIMED=0};
static pthread_mutex_t giant=PTHREAD_MUTEX_INITIALIZER;
static _Thread_local int held;
static handle_t h;
static atomic_int in_cb,draining,done,updates;
static int scenario,unregistered,cleanup,restarts,disposed;
static void n80211_giant_enter(void){assert(!held);pthread_mutex_lock(&giant);held=1;}
static void n80211_giant_exit(void){assert(held);held=0;pthread_mutex_unlock(&giant);}
#define atomic_cas_32(p,x,y) atomic_load(p)
#define atomic_inc_32(p) atomic_fetch_add(p,1)
#define atomic_dec_32(p) atomic_fetch_sub(p,1)
static void delay(int n){assert(!held);draining=1;sched_yield();}
#define ddi_get_driver_private(dip) dip
#define ddi_get_instance(dip) 0
#define ddi_set_driver_private(...) ((void)0)
#define ddi_soft_state_free(s,n) assert((n)==0)
#define pci_config_teardown(...) abort()
#define kmem_free(p,n) do {assert(!held && done && !h.ih_tx_update_refs);disposed++;}while(0)
#define dev_err(...) ((void)0)
#define rw_enter_write(...) assert(held)
#define rw_exit(...) assert(held)
static int iwx_init(struct ifnet *ifp){assert(ifp && held);restarts++;return scenario==3?EIO:0;}
static int iwx_il_quiesce_softc(struct iwx_softc *s,int final,int *r){
 n80211_giant_enter();s->sc_flags=3;*r=1;n80211_giant_exit();
 return 0;
}
static void iwx_il_tx_update(void *arg){
 assert(!held && arg);int n=++updates;
 if(n==1){in_cb=1;while(!draining)sched_yield();
 n80211_giant_enter();assert(!h.ih_tx_update_fn && !h.ih_tx_update_pending);
 n80211_giant_exit();done=1;}
}
static int iwm_gld_unregister(void *p){
 assert(p && !held && done && !h.ih_tx_update_refs);unregistered++;
 return scenario==1 || scenario==3 ? EBUSY:0;
}
static int iwx_il_free_hw(struct iwx_softc *sc){
 assert(sc && !held && done && !h.ih_tx_update_refs);cleanup++;
 return scenario==2 && cleanup==1?EBUSY:0;
}
'''
for name,kind in [('iwm_intr_trampoline','uint_t'),('iwm_intr_tx_update_pending','void'),('iwm_intr_tx_update_drain','void')]:
    c+=extract('iwm/iwm_bus.c',name,kind)
c+=extract('iwx/iwx_glue.c','iwx_il_detach')
c+=r'''
static int claim(void *arg){assert(held);iwm_intr_tx_update_pending(arg);return 1;}
static void *irq(void *arg){assert(iwm_intr_trampoline((caddr_t)arg,NULL)==1);return NULL;}
int main(void){
 for(int i=0;i<400;i++){
  struct iwx_softc sc={.sc_ih=&h};
  struct iwx_il il={.il_sc=&sc,.il_gld=&sc};
  scenario=i%4;in_cb=draining=done=updates=0;
  unregistered=cleanup=restarts=disposed=0;
  h.ih_fn=claim;h.ih_arg=&h;h.ih_tx_update_fn=iwx_il_tx_update;h.ih_tx_update_arg=&il;
  pthread_t t;assert(!pthread_create(&t,NULL,irq,&h));
  while(!in_cb)sched_yield();
  int r=iwx_il_detach(&il,DDI_DETACH);assert(!pthread_join(t,NULL));
  assert(done && draining && unregistered==1 && r==(scenario!=0));
  if(scenario==1 || scenario==3){
   assert(!cleanup && !disposed && restarts==1 && !sc.sc_flags);
   assert(h.ih_tx_update_fn && h.ih_tx_update_arg==&il && il.il_sc==&sc);
   assert(updates==(scenario==1?2:1));
  } else {
   if(scenario==2){
    assert(il.il_state==IWX_IL_FAILED_CLEANUP && !il.il_gld && !disposed);
    assert(iwx_il_detach(&il,DDI_DETACH)==0 && unregistered==1 && cleanup==2);
   }
   assert(disposed==1 && !il.il_sc && updates==1);
  }
 }
 puts("DETACH_RACE=400 PASS ISR/TX drain; unregister failure; restart failure; retained cleanup retry");
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'detach.c';p.write_text(c)
    exe=str(p.with_suffix(''))
    subprocess.run(['gcc','-std=gnu17','-pthread','-Wall','-Werror','-O1','-g','-fno-pie','-no-pie','-fsanitize=address,undefined','-o',exe,str(p)],check=True)
    subprocess.run([exe],check=True,timeout=45)
