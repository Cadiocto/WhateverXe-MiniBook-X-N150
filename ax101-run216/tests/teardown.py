"""Supplemental AX101 tests. Recompile production C with finite synthetic DDI.
Usage: python3 teardown.py path/to/patched-source-root
"""
from pathlib import Path
import tempfile,subprocess,sys
wifi=Path(sys.argv[1])/'src/ports/wifi'
def extract(file,fn,kind='int'):
    s=(wifi/file).read_text()
    i=s.index('\n'+fn+'(')
    return '\n'+kind+' '+s[i+1:s.index('\n}',i)+2]+'\n'
c=r'''
#include <stdlib.h>
#include <stdio.h>
#include <errno.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
#define IWX_SETBITS(...) ((void)0)
#define IWX_CLRBITS(...) ((void)0)
#define DELAY(t) ((void)0)
#define DEVNAME(s) "sim"
#define IWX_DEVICE_FAMILY_BZ 4
#define IWX_FLAG_DETACHING 1
#define IWX_FLAG_HW_ERR 2
#define IWX_FLAG_USE_ICT 4
#define IWX_FLAG_SHUTDOWN 8
#define IWX_ATTACH_RWL 1
#define IWX_ATTACH_TIMEOUTS 2
#define IWX_ATTACH_IEEE80211 4
#define IWX_ATTACH_IF 8
#define IFF_RUNNING 1
#define IEEE80211_NUM_TID 2
#define IEEE80211_BA_AGREED 1
#define IWX_RX_MQ_RING_COUNT 2
#define nitems(a) ((int)(sizeof(a)/sizeof((a)[0])))
struct ieee80211_tx_ba {int ba_state;};
struct ieee80211_node {struct ieee80211_tx_ba ni_tx_ba[2];};
struct ifnet {int if_flags;};
struct ieee80211com {struct ieee80211_node *ic_bss;struct ifnet ic_if;};
struct map {int dm_bound,dm_nsegs;};
struct iwx_rx_data {void *m,*m_hold;struct map *map;};
struct iwx_rxba_data {int session_timer;};
struct iwx_dma_info {struct map *map;struct iwx_softc *owner;void *vaddr;
 struct {void *ds_acc,*ds_hdl,*ds_kva;} seg; int size,paddr;};
struct iwx_self_init_dram {struct iwx_dma_info *paging,*fw;int paging_cnt,lmac_cnt,umac_cnt;};
struct iwx_il {void *il_dip;};
struct iwx_fw_info {
 void *fw_rawdata,*iml,*pnvm,*dbg_dest_tlv_v1;
 size_t fw_rawsize,iml_len,pnvm_len;int fw_status,fw_sects[1];
};
struct iwx_softc {
 struct iwx_fw_info sc_fw; struct iwx_dma_info fw_mon;
 int sc_hw_may_dma,sc_dma_error,sc_flags,sc_device_family,pnvm_segs,pnvm_size,sc_nic_locks;
 struct iwx_self_init_dram init_dram;
 struct iwx_dma_info iml_dma,pnvm_dma,pnvm_seg_dma[2],ict_dma,ctxt_info_dma,prph_scratch_dma,prph_info_dma;
 struct ieee80211com sc_ic;
 struct {struct iwx_rx_data data[2];} rxq;
 int txq[2],sc_attach_state,ioctl_rwl,sc_sh,sc_sz;
 struct iwx_rxba_data sc_rxba_data[2];
 struct {struct iwx_il *dv_private;} sc_dev;
 void *sc_nswq,*sc_ih;
};
enum {IWM_INTR_ALLOCATED=1,IWM_INTR_HANDLER_INSTALLED,IWM_INTR_DISABLED,
 IWM_INTR_ENABLED,IWM_INTR_HANDLER_REMOVED,IWM_INTR_FREED};
typedef int ddi_intr_handle_t;
typedef struct {int ih_state,ih_count,ih_cap,*ih_table;} *pci_intr_handle_t;
#define DDI_SUCCESS 0
#define DDI_INTR_FLAG_BLOCK 1
static int error,giant,master,attempt,drop,segments,unloaded,destroyed,irq,waited,rings,timers,unmap;
static int fault(int id) {if(error==id){error=0;return EIO;}return 0;}
static int stop_master(void){attempt++;return master=!fault(1);}
static int own(int id){assert(master && giant);return fault(id);}
static int release(int id,int *v){int result=own(id);if(!result)(*v)++;return result;}
static int intr(int id){assert(!giant);return fault(id);}
#define iwx_poll_bit(...) stop_master()
#define iwx_disable_rx_dma(sc) fault(2)
#define bus_dmamap_sync(...) ((void)0)
#define bus_dmamap_unload(t,m) unload(m)
static int unload(struct map*m){int r=release(3,&unloaded);if(!r)m->dm_bound=0;return r;}
#define bus_dmamap_destroy(t,m) release(4,&destroyed)
#define bus_dmamem_unmap(...) do {assert(master);unmap++;} while(0)
#define bus_dmamem_free(...) release(5,&segments)
#define bus_dmamap_load_mbuf(...) EIO
static void put(void *v,size_t n){
 if(v && n){assert(giant && master);drop++;(free)(v);}}
#define free(v,t,n) put(v,n)
#define ieee80211_delba_request(...) abort()
#define iwx_disable_interrupts(...) assert(giant)
#define iwx_update_rx_desc(...) ((void)0)
#define m_freem(...) abort()
#define iwx_reset_rx_ring(...) assert(master)
#define iwx_reset_tx_ring(...) own(6)
#define iwx_sw_reset(...) assert(master)
#define iwx_conf_msix_hw(...) assert(master)
#define iwx_enable_rfkill_int(...) assert(master)
#define iwx_check_rfkill(...) assert(master)
#define iwx_prepare_card_hw(...) own(7)
#define ddi_intr_enable(...) intr(8)
#define ddi_intr_block_enable(...) intr(8)
#define ddi_intr_disable(...) intr(9)
#define ddi_intr_block_disable(...) intr(9)
#define ddi_intr_remove_handler(...) intr(10)
#define ddi_intr_free(...) intr(11)
#define iwm_intr_tx_update_drain(...) assert(!giant)
#define kmem_free(p,n) do {assert(!giant);(free)(p);irq++;}while(0)
#define n80211_giant_enter() do{assert(!giant);giant=1;}while(0)
#define n80211_giant_exit() do{assert(giant);giant=0;}while(0)
#define rw_enter_write(...) assert(giant)
#define rw_exit(...) assert(giant)
#define iwx_stop(...) EBUSY
#define iwx_il_drain_tasks(...) assert(giant)
#define n80211_taskq_wait(...) do{assert(!giant);waited++;}while(0)
#define timeout_del(x) do{assert(giant && waited);*(x)=1;}while(0)
#define timeout_wait(x) do{assert(*(x)==1);timers++;}while(0)
#define ieee80211_ifdetach(...) assert(waited && giant)
#define iwx_free_tx_ring(...) (assert(irq==2 && waited>=2), release(12,&rings))
#define iwx_free_rx_ring(...) own(13)
#define iwm_dma_mblk_check(...) (assert(il!=NULL),own(14))
#define n80211_taskq_destroy(...) assert(giant && waited>=2)
#define iwx_rw_destroy(...) assert(giant)
#define bus_space_unmap(...) assert(!giant && master && irq==2)
'''
c+=extract('iwx/build/if_iwx_illumos.c','iwx_fw_info_free','void')
for name in ['iwx_apm_stop','iwx_dma_contig_free','iwx_ctxt_info_free_fw_img','iwx_ctxt_info_free_paging','iwx_stop_device']:
    c+=extract('iwx/build/if_iwx_illumos.c',name)
for name in ['iwm_intr_enable','iwm_intr_disestablish']:
    c+=extract('iwm/iwm_bus.c',name)
for name in ['iwx_il_wait_tasks','iwx_il_quiesce_softc','iwx_il_free_hw']:
    c+=extract('iwx/iwx_glue.c',name,'void' if name.endswith('tasks') else 'int')
c+=r'''
static void test(int fail,int block,int flags,int family){
 error=fail;
 giant=master=attempt=drop=segments=unloaded=destroyed=irq=waited=rings=timers=unmap=0;
 struct iwx_softc x={0}; struct iwx_il il={0}; struct map map[12]={0};
 x.sc_fw.fw_rawdata=malloc(64);x.sc_fw.fw_rawsize=64;
 x.sc_fw.iml=malloc(16);x.sc_fw.iml_len=16;x.sc_fw.dbg_dest_tlv_v1=x.sc_fw.fw_rawdata;
 x.sc_dev.dv_private=&il; x.sc_sh=1;x.sc_nswq=&x;x.sc_attach_state=flags;
 x.sc_hw_may_dma=1;x.sc_device_family=family;x.pnvm_segs=2;x.pnvm_size=512;
 x.init_dram.paging=calloc(1,sizeof(x.iml_dma));x.init_dram.paging_cnt=1;
 x.init_dram.fw=calloc(2,sizeof(x.iml_dma));x.init_dram.lmac_cnt=x.init_dram.umac_cnt=1;
 struct iwx_dma_info *d[]={&x.iml_dma,&x.pnvm_dma,x.pnvm_seg_dma,x.pnvm_seg_dma+1,
  &x.ict_dma,&x.ctxt_info_dma,&x.prph_scratch_dma,&x.prph_info_dma,x.init_dram.paging,x.init_dram.fw,x.init_dram.fw+1,&x.fw_mon};
 for(int i=0;i<nitems(d);i++){d[i]->owner=&x;d[i]->map=&map[i];map[i].dm_bound=1;
 d[i]->vaddr=d[i]->seg.ds_hdl=&map[i];}
 pci_intr_handle_t ih=calloc(1,sizeof(*ih));ih->ih_table=calloc(1,sizeof(int));
 ih->ih_count=1;ih->ih_state=IWM_INTR_HANDLER_INSTALLED;ih->ih_cap=block;x.sc_ih=ih;
 assert(iwm_intr_enable(ih)==(fail==8?EIO:0));
 if(fail==7){struct map bound={1,1};for(int i=0;i<2;i++){x.rxq.data[i].m=&x;x.rxq.data[i].map=&bound;}
  n80211_giant_enter();assert(iwx_stop_device(&x)==EIO);n80211_giant_exit();}
 int r=iwx_il_free_hw(&x);assert(!giant && !error);
 if(fail && fail!=7 && fail!=8){assert(r!=0 && x.sc_sh);
  if(fail==1){assert(x.sc_hw_may_dma && x.sc_dma_error && !segments && !irq);}
  if(fail==2){assert(!x.sc_hw_may_dma && x.sc_dma_error && !segments && !irq);}
  if(fail>=3 && fail<=5){assert(x.sc_dma_error && !segments && !irq);}
  if(fail>=9 && fail<=11){assert(!irq && !rings && x.sc_ih);}
  assert(!iwx_il_free_hw(&x));}
 else assert(!r);
 assert(!giant && master && irq==2 && !x.sc_ih && !x.sc_sh && !x.sc_hw_may_dma && !x.sc_dma_error);
 assert(!x.sc_fw.fw_rawdata && !x.sc_fw.iml && !x.sc_fw.dbg_dest_tlv_v1);
 assert(attempt==(fail==1?2:1) && drop==4 && !x.pnvm_segs && !x.pnvm_size);
 assert(unloaded==12 && destroyed==12 && unmap==12 && segments==12 && !x.sc_attach_state);
 assert(timers==((flags & IWX_ATTACH_TIMEOUTS)?2:0));
}
int main(void){
 assert(iwm_intr_enable(NULL)==EINVAL && !iwm_intr_disestablish(NULL));
 int count=0;
 for(int f=0;f<=14;f++) for(int b=0;b<=1;b++) for(int s=0;s<16;s++) for(int family=3;family<=4;family++){
   test(f,b,s,family);count++;}
 printf("TEARDOWN_CASES=%d PASS 12 DMA buffers + raw FW & IML each; injected DDI errors 1..14; no hardware\n",count);
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'teardown.c';p.write_text(c)
    exe=str(p.with_suffix(''))
    subprocess.run(['gcc','-std=gnu17','-Wall','-Werror','-O1','-g','-fno-pie','-no-pie','-fno-omit-frame-pointer','-fsanitize=address,undefined','-o',exe,str(p)],check=True)
    subprocess.run([exe],check=True)
