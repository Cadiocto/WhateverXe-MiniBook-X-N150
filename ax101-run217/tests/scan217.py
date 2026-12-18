"""Extract and execute actual AX217 RX/notification/command code under ASan."""
from pathlib import Path
import subprocess,sys,tempfile
src=Path(sys.argv[1])/'src/ports/wifi/iwx'
h=(src/'build/dev/pci/if_iwxvar.h').read_text()
c=(src/'build/if_iwx_illumos.c').read_text()
gl=(src/'iwx_glue.c').read_text()
g=(src/'../iwm/iwm_gld.c').read_text()
def seg(t,a,b):
    return t[t.index(a):t.index(b,t.index(a))]
assert c.count('&& sc->ax217.state != AX_BUSY) {')==2
assert 'if (ic->ic_des_esslen == 0 || sc->ax217.state == AX_BUSY)' in c
assert 'if (len < minsz + sizeof(*notif))' in seg(c,'case IWX_SCAN_COMPLETE_UMAC:','case IWX_SCAN_ITERATION_COMPLETE_UMAC:')
assert 'qid < nitems(sc->txq)' in c and 'idx < IWX_TX_RING_COUNT' in c
assert all('"_ax217_ap%02d"'%i in g for i in range(48))
assert 'sc->ax217.state = AX_IDLE;' in c
# A malformed MPDU must not consume bytes of a different RX notification.
def bound(line):
    expr=seg(line,'size_t maxlen = ',';').split(' = ')[1]
    assert set(expr.split()) <= {'len','minsz','offset','-','IWX_RBUF_SIZE'}
    return eval(expr,{'__builtins__':{}},dict(len=80,minsz=8,offset=0,IWX_RBUF_SIZE=4096))
assert bound(c)==72 and bound(c.replace('size_t maxlen = len - minsz;',
                                      'size_t maxlen = IWX_RBUF_SIZE - offset - minsz;'))>72
pre=r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
#define IWX_SCAN_OFFLOAD_COMPLETED 1
#define IWX_FLAG_DETACHING 1
#define IWX_FLAG_SHUTDOWN 2
#define IWX_FLAG_HW_ERR 4
#define IWX_FLAG_SCANNING 8
#define IWX_FLAG_BGSCAN 16
#define IEEE80211_F_BGSCAN 32
#define IEEE80211_S_RUN 4
#define IFF_RUNNING 1
'''
stub=r'''
struct ifnet {int if_flags,if_snd;};
struct iwx_il {unsigned il_tx_backpressure;};
struct ieee80211com {int ic_state,ic_flags;struct ifnet ic_if;};
struct iwx_softc {struct ax217_cache ax217;int sc_flags,sc_dma_error;struct ieee80211com sc_ic;struct {void *dv_private;} sc_dev;};
struct iwm_il_state {int s_running,s_connected;};
static unsigned calls,aborts,joins,fail;static uint64_t now;
uint64_t gethrtime(void){return now;}
void iwm_il_getstate(struct iwx_softc *s,struct iwm_il_state *st){
 st->s_running=s->sc_ic.ic_if.if_flags;st->s_connected=s->sc_ic.ic_state==4;}
int ax216_control(struct iwx_softc *s,void *a,int l,void *b){
 assert(!l&&!a&&!b);joins++;s->sc_ic.ic_if.if_flags=0;return 0;}
int iwx_initiate_scan(struct iwx_softc *s,int bg){
 assert(bg && s->ax217.state==AX_BUSY);calls++;return fail?ENOMEM:0;}
int iwx_umac_scan_abort(struct iwx_softc *s){aborts++;return 0;}
'''
test=r'''
#include <pthread.h>
#include <stdlib.h>
typedef int mblk_t;
#define IC2IFP(i) (&(i)->ic_if)
static pthread_mutex_t giant=PTHREAD_MUTEX_INITIALIZER;
static pthread_barrier_t barrier;
static struct iwx_softc dev;
static struct iwx_il il;
static unsigned started,refused,observed;
#define N 20000
static void n80211_giant_enter(void){assert(!pthread_mutex_lock(&giant));}
static void n80211_giant_exit(void){assert(!pthread_mutex_unlock(&giant));}
static unsigned atomic_swap_32(unsigned *p,unsigned v){unsigned a=*p;*p=v;return a;}
static int ifq_try_enqueue(int *q,mblk_t *mp) {
 assert(dev.ax217.state==AX_BUSY && *q==0);
 if(!(*mp%5)){refused++;return ENOSPC;}
 *q=1;return 0;
}
static void iwx_start(struct ifnet *ifp){assert(ifp->if_snd==1);started++;ifp->if_snd=0;}
'''+seg(gl,'int\niwx_il_tx_try(', '/* Called for malformed')+r'''
static void *load(void *arg) {
 uint8_t b[42]={0x80};
 b[10]=b[16]=2;b[34]=1;b[37]=1;b[38]='A';b[39]=3;b[40]=1;b[41]=36;
 for(int i=0;i<N;i++){
  pthread_barrier_wait(&barrier);
  if(arg){
   int mp=i;
   assert(iwx_il_tx_try(&dev,&mp)==!!(i%5));assert(mp==i);
  }else{
   n80211_giant_enter();
   assert(dev.ax217.state==AX_BUSY);
   ax217_observe(&dev.ax217,b,sizeof b,36,5180,59);
   observed+=dev.ax217.count;
   n80211_giant_exit();
  }
  pthread_barrier_wait(&barrier);
 }
 return NULL;
}
static void stress(void){
 pthread_t tx,rx;
 fail=0;
 dev.sc_ic.ic_state=4;dev.sc_ic.ic_if.if_flags=1;dev.sc_dev.dv_private=&il;
 assert(!pthread_barrier_init(&barrier,NULL,3));
 assert(!pthread_create(&tx,NULL,load,&dev));assert(!pthread_create(&rx,NULL,load,NULL));
 for(unsigned i=0;i<N;i++){
  n80211_giant_enter();now+=4000000000ULL;
  assert(!ax217_request(&dev,0));n80211_giant_exit();
  pthread_barrier_wait(&barrier);
  pthread_barrier_wait(&barrier);
  n80211_giant_enter();
  assert(ax217_complete(&dev.ax217,1,0,1,1));
  assert(dev.ax217.state==AX_READY && dev.sc_ic.ic_state==4 && dev.sc_ic.ic_if.if_flags);
  n80211_giant_exit();
 }
 assert(!pthread_join(tx,NULL)&&!pthread_join(rx,NULL));
 assert(!pthread_barrier_destroy(&barrier));
 assert(started+refused==N && observed==N && refused==N/5 && il.il_tx_backpressure);
 printf("CONCURRENT=PASS mock giant + queue, real TX admission %u accepted %u refused, %u RX observations during scans\n",started,refused,observed);
}
int main(void){
 struct iwx_softc s={0}; struct ax217_cache *q=&s.ax217;
 char out[128];uint8_t b[80]={0x80};unsigned i,x=1009;
 b[10]=b[16]=2;b[34]=1;b[37]=1;b[38]='A';b[39]=3;b[40]=1;b[41]=36;
 s.sc_ic.ic_state=4;s.sc_ic.ic_if.if_flags=1;
 q->checking=1;
 assert(ax217_request(&s,0)==EBUSY && !calls);
 q->checking=2;
 assert(!ax217_read(&s,"_ax218_io",out,sizeof(out)));
 assert(!strcmp(out,"145-0-0-0-0-0-0-0-0-0-2"));
 for(i=0;i<100000;i++){
  now+=4000000000ULL;assert(!ax217_request(&s,0));assert(!ax217_request(&s,0));
  assert(calls==i+1 && q->state==AX_BUSY && !joins && !q->count);
  assert(ax217_complete(q,0,0,1,1)&&q->state==AX_BUSY);
  assert(ax217_complete(q,1,1,1,1)&&q->state==AX_BUSY);
  ax217_observe(q,b,42,36,5180,51);ax217_observe(q,b,42,36,5180,71);
  assert(q->count==1 && q->ap[0].rssi==71 && !q->ap[0].sec);
  assert(ax217_read(&s,"_ax217_ap00",out,sizeof(out)));
  if(i%3==0){
   assert(!ax217_request(&s,1));assert(ax217_request(&s,0)==EBUSY);
   assert(ax217_complete(q,1,0,1,1)&&q->state==AX_FAILED);
  }else{
   assert(ax217_complete(q,1,0,1,i%3==1));
   if(i%3==1){
    assert(q->state==AX_READY && !ax217_read(&s,"_ax217_ap00",out,sizeof(out)));
    assert(strstr(out,"-36-5180-71-0-02000000000041"));
   }else assert(!q->count && q->state==AX_FAILED);
  }
  assert(ax217_request(&s,0)==EBUSY && s.sc_ic.ic_state==4);
 }
 q->state=AX_BUSY;
 for(i=0;i<256;i++){b[11]=b[17]=i;ax217_observe(q,b,42,36,5180,200);}
 assert(q->count==48 && q->overflow);
 q->count=0;
 uint8_t rsn[]={48,18,1,0,0,15,172,4,1,0,0,15,172,4,1,0,0,15,172,2};
 memcpy(b+42,rsn,sizeof(rsn));b[34]=17;
 for(i=43;i<62;i++){ax217_observe(q,b,i,36,5180,51);assert(!q->count);}
 ax217_observe(q,b,62,1,2412,51);assert(!q->count);
 ax217_observe(q,b,62,36,5180,51);assert(q->count==1 && q->ap[0].sec==1);
 b[47]=2;ax217_observe(q,b,62,36,5180,51);assert(q->ap[0].sec==2);
 b[47]=4;
 b[61]=8;ax217_observe(q,b,62,36,5180,51);assert(q->ap[0].sec==2);
 for(i=0;i<250000;i++){
  x=x*1664525u+1013904223u;b[36+x%44]=x>>24;
  ax217_observe(q,b,x%81,36,5180,10);ax217_psk(b+36,x%45);
 }
 assert(ax217_complete(q,1,0,2,1) && q->state==AX_FAILED);
 now+=4000000000ULL;fail=1;assert(ax217_request(&s,0)==ENOMEM);
 for(i=0;i<10000;i++){
  assert(!ax217_request(&s,2));assert(ax217_request(&s,0)==ENETDOWN);
  assert(!ax217_request(&s,3));s.sc_ic.ic_if.if_flags=1;
 }
 s.sc_flags=IWX_FLAG_DETACHING;assert(ax217_request(&s,0)==ENXIO);
 assert(ax217_request(&s,3)==ENXIO);
 printf("PASS fake_FW=100000 RX_mutations=250000 ON_OFF=10000 abort=%u maxAP=%d\n",aborts,AX217_NAP);
 stress();
}
'''
with tempfile.TemporaryDirectory() as d:
    code=pre+seg(h,'#define AX217_NAP','struct iwx_softc {')+seg(c,'static int\nax217_psk','void\niwx_rx_mpdu_mq(')+stub+seg(gl,'extern int iwx_initiate_scan','/* ---')+test
    Path(d,'test.c').write_text(code)
    subprocess.run('gcc -pthread -O1 -g -no-pie -fsanitize=address,undefined -fno-sanitize-recover=all test.c'.split(),cwd=d,check=True)
    subprocess.run(['./a.out'],cwd=d,check=True)
