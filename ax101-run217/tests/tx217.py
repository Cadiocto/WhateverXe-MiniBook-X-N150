"""Run extracted production completion paths with inert DMA and notification fixtures."""
import sys,subprocess,tempfile
from pathlib import Path
src=Path(sys.argv[1])/'src/ports/wifi/iwx/build'
h=(src/'dev/pci/if_iwxreg.h').read_text()
c=(src/'if_iwx_illumos.c').read_text()
def body(t,name,end='\n}'):
    a=t.index(name)
    return t[a:t.index(end,a)+len(end)]
pre=r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
#define IWX_FIRST_AGG_TX_QUEUE 2
#define IWX_DQA_CMD_QUEUE 0
#define IWX_TX_RING_COUNT 256
#define IWX_FLAG_HW_ERR 8
#define IWX_TX_STATUS_MSK 255
#define IWX_TX_STATUS_SUCCESS 1
#define IWX_TX_STATUS_DIRECT_DONE 2
#define nitems(a) (sizeof(a)/sizeof((a)[0]))
#define IC2IFP(i) (&(i)->ic_if)
#define le16toh(v) (v)
#define le32toh(v) (v)
struct ifnet { int if_oerrors; };
struct ieee80211com {struct ifnet ic_if;};
struct iwx_cmd_header {uint8_t code,flags,idx,qid;};
struct iwx_rx_packet { uint32_t len;struct iwx_cmd_header hdr;uint8_t data[2048];};
struct iwx_rx_data {int unused;};
struct map {int dm_bound;};
struct iwx_tx_data {void *m;struct map *map;uint64_t home_run,home_post;};
#define gethrtime() 9100000000ULL
struct iwx_tx_ring {int tail,tail_hw,queued,qid;struct iwx_tx_data data[256];};
struct iwx_softc { struct ieee80211com sc_ic; struct iwx_tx_ring txq[10]; int sc_tx_timer[10],max_tfd_queue_size,sc_dma_error,sc_flags; struct {unsigned tx_fail,last_tx,leaving,published,disabled,home_ok,trials,attempts,tx_bad,checking,suspect;uint64_t tx_ok,started,last_rx;} ax217; };
static int retired;
#define iwx_rx_packet_len(p) ((p)->len+4)
#define iwx_rx_packet_payload_len(p) ((p)->len)
#define iwx_clear_oactive(...) ((void)0)
#define iwx_clear_tx_desc(...) ((void)0)
#define iwx_tx_update_byte_tbl(...) ((void)0)
static int iwx_txd_done(struct iwx_softc *s,struct iwx_tx_data *d){retired++;d->m=NULL;return 0;}
'''
test=r'''
int main(void) {
 static struct iwx_softc s;
 struct iwx_rx_packet p={0};
 struct iwx_tx_resp *r=(void*)p.data;
 struct iwx_tx_ring *q=&s.txq[1];
 s.max_tfd_queue_size=256;q->qid=1;q->queued=2;
 q->data[0].m=q->data[1].m=&s;
 p.hdr.qid=1;
 r->frame_count=1;
 const unsigned full=sizeof(*r)+4;
 p.data[sizeof(*r)]=1;
 for(unsigned i=0;i<full;i++){
  p.len=i;s.sc_tx_timer[1]=7;
  iwx_rx_tx_cmd(&s,&p,NULL);
  if(retired || s.sc_tx_timer[1]!=7) {
   printf("FAIL truncated TX payload=%u need=%u retired=%d timer=%d\n",i,full,retired,s.sc_tx_timer[1]);
   return 1;
  }
 }
 p.len=full;
 for(unsigned i=0;i<256;i++){
  if(i && i<10)continue;
  p.hdr.qid=i;
  iwx_rx_tx_cmd(&s,&p,NULL);
  assert(!retired);
 }
 p.hdr.qid=1;r->frame_count=0;
 iwx_rx_tx_cmd(&s,&p,NULL);
 assert(!retired&&s.sc_tx_timer[1]==7);
 r->frame_count=1;
 for(unsigned i=3;i<65536;i++)
  assert(iwx_txq_advance(&s,q,i)!=0 && !retired && q->tail_hw==0);
 iwx_rx_tx_cmd(&s,&p,NULL);
 assert(q->tail==1&&q->queued==1&&retired==1);
 assert(!iwx_txq_advance(&s,q,1)&&retired==1);
 q->tail_hw=255;
 assert(!iwx_txq_advance(&s,q,0)&&retired==2&&q->queued==0);
 for(int i=0;i<13;i++){
  memset(&s,0,sizeof(s));s.max_tfd_queue_size=256;q->qid=1;q->queued=1;
  struct iwx_tx_data *d=&q->data[0];
  s.ax217.started=5000000000ULL;s.ax217.trials=s.ax217.checking=1;
  d->home_post=i==3?6000000000ULL:i==4?9200000000ULL:9000000000ULL;
  d->home_run=i==1?1:i==2?0:s.ax217.started;
  d->m=&s;
  s.ax217.leaving=i==5;s.ax217.disabled=i==6;s.ax217.published=i==7;
  if(i==8)s.ax217.last_rx=9010000000ULL;
  p.hdr.idx=(i==9);
  r->status.status=i==10?2:i==11?3:1;
  p.data[sizeof(*r)]=i==12?0:1;
  iwx_rx_tx_cmd(&s,&p,NULL);
  assert(s.ax217.home_ok==(i==0)&&s.ax217.checking==(i!=0));
  assert(s.ax217.tx_bad==(i==11));
  assert(s.ax217.tx_ok==(i==0?9000000000ULL:0));
  iwx_rx_tx_cmd(&s,&p,NULL);
  assert(s.ax217.home_ok==(i==0)&&s.ax217.tx_bad==(i==11));
 }
 puts("TL23_TX_EPOCH=PASS");
 puts("TX217 PASS all short records, invalid queues, zero count, stale/ahead/duplicate and wrap");
}
'''
with tempfile.TemporaryDirectory() as td:
    text=pre
    for name in ('iwx_agg_tx_status','iwx_tx_resp'):
        text+=body(h,'struct '+name+' {')+' __attribute__((packed));\n'
    text+=body(c,'int\niwx_txq_advance(')+'\n'+body(c,'void\niwx_rx_tx_cmd(')+test
    Path(td,'tx.c').write_text(text)
    subprocess.run('gcc -O1 -g -no-pie -fsanitize=address,undefined -fno-sanitize-recover=all tx.c'.split(),cwd=td,check=True)
    subprocess.run(['./a.out'],cwd=td,check=True,timeout=10)
