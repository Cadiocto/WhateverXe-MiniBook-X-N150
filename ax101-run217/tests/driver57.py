"""Extract RC4 functions exactly. User-mode C execution with fake DMA, no module build."""
from pathlib import Path
import sys,subprocess,tempfile,hashlib,ast
base=Path(sys.argv[1])
c=(base/'run106-generated-iwx-source.c').read_text()
assert hashlib.sha256(c.encode()).hexdigest()=='48eddec87c02eb614e73ea7dca7cdb81dde1f9bad907d102109fae403da93145'
h=Path(sys.argv[2]).read_text()
def body(t,name):
    a=t.index(name)
    return t[a:t.index('\n}',a)+2]
def compile_run(name,src):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'control.c'
        path.write_text(src)
        subprocess.run(['gcc','-std=gnu99','-Wall','-O1','-g','-no-pie','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all',str(path),'-o',d+'/control'],check=True)
        subprocess.run([d+'/control'],check=True,timeout=12)
        print(name,'ASAN_UBSAN=PASS')
pre=next(ast.literal_eval(n.value) for n in ast.parse(Path(__file__).with_name('tx217.py').read_text()).body
         if isinstance(n,ast.Assign) and n.targets[0].id=='pre')
pre=pre.replace('int if_oerrors;', 'int if_oerrors, if_timer, if_flags; void *if_softc;')
for name in ('iwx_agg_tx_status','iwx_tx_resp'):
    pre+=body(h,'struct '+name+' {')+' __attribute__((packed));\n'
pre+='''
#define IFF_DEBUG 4
#define IWX_FLAG_SHUTDOWN 16
#define DEVNAME(s) "fake"
#define iwx_dump_driver_status(s) ((void)0)
#define iwx_nic_error(s) ((void)0)
#define ieee80211_watchdog(s) ((void)0)
static int resets;
#define iwx_schedule_init_task(s) (resets++)
'''
tx=pre+'\n'.join(body(c,k) for k in ('int\niwx_txq_advance(','void\niwx_rx_tx_cmd(','void\niwx_watchdog('))
compile_run('TX_WATCHDOG',tx+r'''
int main(void){
 static struct iwx_softc s;
 struct iwx_rx_packet p={0};
 struct iwx_tx_resp *r=(void*)p.data;
 struct iwx_tx_ring *q=&s.txq[1];
 struct ifnet *ifp=&s.sc_ic.ic_if;
 p.hdr.qid=1;
 p.len=sizeof(*r)+4;
 r->frame_count=1;
 r->status.status=IWX_TX_STATUS_SUCCESS;
 for(int k=0;k<6;k++){
  memset(&s,0,sizeof(s)); ifp->if_softc=&s; retired=resets=0;
  s.max_tfd_queue_size=256; q->qid=1; q->queued=2; q->tail=q->tail_hw=7;
  q->data[7].m=q->data[8].m=&s; s.sc_tx_timer[1]=15;
  p.hdr.idx=k==1?6:7; p.data[sizeof(*r)]=(unsigned[]){8,7,9,10,8,7}[k];
  if(k==4)s.sc_flags=IWX_FLAG_SHUTDOWN;
  if(k==5)r->status.status=3;
  iwx_rx_tx_cmd(&s,&p,NULL);
  int timer=s.sc_tx_timer[1];
  assert(retired+q->queued==2);
  if(k==1||k==3||k==5)assert(!retired);
  if(k==2)assert(retired==2);
  if(k==0||k==4)assert(retired==1);
  int errs=ifp->if_oerrors;
  for(int j=0;j<20;j++)iwx_watchdog(ifp);
  printf("TX57 case=%d ssn=%u queued=%d retired=%d timer=%d errorsBeforeTicks=%d resets=%d\n",
         k,p.data[sizeof(*r)],q->queued,retired,timer,errs,resets);
  if(k==3)assert(timer==15 && resets==1);
  if(k==0||k==1||k==5)assert(!timer&&!resets&&q->queued);
  if(k==5)assert(errs==1);
 }
 puts("OBSERVED_RC4_TIMER_CLEARED_WITH_PENDING proposed for TL review, no RF conclusion");
}
''')
rx=r'''
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <errno.h>
#include <string.h>
#define BUS_DMA_READ 1
#define BUS_DMA_NOWAIT 2
#define BUS_DMASYNC_PREREAD 4
#define IWX_FLAG_HW_ERR 8
struct mbuf {int id;};
struct map {int dm_bound;};
struct iwx_rx_data {struct map *map; struct mbuf *m,*m_hold;};
struct iwx_rx_ring {struct iwx_rx_data data[1];};
struct iwx_softc {struct iwx_rx_ring rxq;int sc_dma_error,sc_dmat,sc_flags;};
static int fault,loads,frees,posts;
static struct mbuf old={1},fresh={2};
#define iwm_dma_mblk_alloc(tag,size) (fault==1?NULL:&fresh)
#define m_freem(m) do{assert((m)==&fresh);assert(!frees++);}while(0)
#define bus_dmamap_sync(...) ((void)0)
#define iwx_update_rx_desc(...) (posts++)
static int bus_dmamap_unload(int tag,struct map *m){
 assert(m->dm_bound);
 if(fault==2)return EIO;
 m->dm_bound=0;return 0;
}
static int bus_dmamap_load_mbuf(int tag,struct map *m,struct mbuf *v,int flags){
 assert(!m->dm_bound);assert(v==(loads?&old:&fresh));loads++;
 if(fault==3||fault==4||fault==5){
  if(fault==3){m->dm_bound=1;return EIO;}
  if(loads==1||fault==5)return EIO;
 }
 m->dm_bound=1;return 0;
}
'''
rx+=body(c,'int\niwx_rx_addbuf(')
compile_run('RX_DMA',rx+'''
int main(void){
 for(int i=0;i<8192;i++){
  struct iwx_softc s={0};
  struct map m={1};
  struct iwx_rx_data *d=s.rxq.data;
  d->map=&m;d->m=&old;loads=frees=posts=0;fault=i%8;
  if(fault==6)d->m_hold=&fresh;
  if(fault==7)m.dm_bound=0;
  int rc=iwx_rx_addbuf(&s,4096,0);
  switch(fault){
   case 0:assert(!rc&&posts==1&&d->m==&fresh&&d->m_hold==&old&&m.dm_bound&&!frees);break;
   case 1:assert(rc==ENOBUFS&&d->m==&old&&m.dm_bound&&!loads&&!posts);break;
   case 2:assert(rc==EIO&&frees==1&&d->m==&old&&s.sc_dma_error&&m.dm_bound);break;
   case 3:assert(rc==EIO&&d->m==&fresh&&d->m_hold==&old&&m.dm_bound&&!frees);break;
   case 4:assert(rc==EIO&&d->m==&old&&!d->m_hold&&m.dm_bound&&loads==2&&posts==1&&frees==1);break;
   case 5:assert(rc==EIO&&d->m==&old&&d->m_hold==&fresh&&!m.dm_bound&&!frees);break;
   case 6:assert(rc==EBUSY&&!loads&&!posts);break;
   case 7:assert(rc==EINVAL&&!loads&&!posts);break;
  }
  if(fault==2||fault==3||fault==5)assert(s.sc_flags&IWX_FLAG_HW_ERR);
  if(s.sc_dma_error||d->m_hold)assert(iwx_rx_addbuf(&s,4096,0)==EBUSY);
 }
 puts("RX57=PASS 8192 calls, 8 buffer ownership paths, inert DMA");
}
''')
