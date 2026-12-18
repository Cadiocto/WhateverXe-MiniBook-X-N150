"""Production STA removal and firmware fault handling. No radio or DMA."""
from pathlib import Path
import tempfile,subprocess,sys,re,os
root=Path(sys.argv[1])/'src/ports/wifi/iwx/build'
c=(root/'if_iwx_illumos.c').read_text()
h=(root/'dev/pci/if_iwxvar.h').read_text()
reg=(root/'dev/pci/if_iwxreg.h').read_text()
def fn(n):
    a=re.search(r'(?m)^(static )?(int|void)\n'+n+r'\([^;]*?\)\n\{',c).start()
    return c[a:c.index('\n}',a)+2]+'\n'
def chunk(a,b):return h[h.index(a):h.index(b,h.index(a))]
pre=r'''
#include <stdio.h>
#include <stdint.h>
#include <errno.h>
#include <string.h>
#include <assert.h>
#include <stdlib.h>
#define IWX_FIRST_AGG_TX_QUEUE 2
#define IWX_LAST_AGG_TX_QUEUE 9
#define IWX_MAX_TID_COUNT 8
#define IWX_DQA_CMD_QUEUE 0
#define IWX_STATION_ID 0
#define IWX_FW_CMD_VER_UNKNOWN 255
#define IWX_FLAG_SHUTDOWN 1
#define IWX_FLAG_DETACHING 2
#define IWX_FLAG_STA_ACTIVE 4
#define IWX_FLAG_HW_ERR 8
#define IEEE80211_NUM_TID 16
#define IEEE80211_BA_AGREED 1
#define DEVNAME(s) "mock"
#define nitems(a) (sizeof(a)/sizeof((a)[0]))
#define iwx_lookup_cmd_ver(a,b,c) 3
#define ieee80211_delba_request(a,b,c,d,e) ((void)0)
struct ieee80211_tx_ba { int ba_state; };
struct ieee80211_node { struct ieee80211_tx_ba ni_tx_ba[16]; };
struct iwx_node {struct ieee80211_node in_ni; int in_flags;};
struct ieee80211com {int ic_state;};
struct iwx_tx_ring {int tid,qid;};
''' + chunk('#define AX217_NAP','struct iwx_softc {') + r'''
struct iwx_softc {
 struct ieee80211com sc_ic; struct ax217_cache ax217;
 int sc_flags,sc_generation,qenablemsk,sc_rx_ba_sessions,aggqid[16];
 struct iwx_tx_ring txq[10]; struct {int start_tidmask,stop_tidmask;} ba_tx,ba_rx;
};
static int mask,fail,removed,init;
static uint64_t now;
#define gethrtime() now
#define splassert(x) ((void)0)
#define iwx_schedule_init_task(sc) (++init)
#define wakeup(x) ((void)0)
#define iwx_flush_sta(s,i) 0
#define iwx_disable_mgmt_queue(s) 0
static int iwx_disable_txq(struct iwx_softc *s,int id,int qid,int tid){
 assert(qid>=2 && qid<=9 && (mask&(1<<qid)) && s->txq[qid].tid==tid);
 if(qid==fail)return EIO;
 mask&=~(1<<qid);s->qenablemsk=mask;return 0;
}
static int iwx_rm_sta_cmd(struct iwx_softc *s,struct iwx_node *in){
 removed++;return mask?EBUSY:0;
}
'''
assert re.search(r'IWX_LAST_AGG_TX_QUEUE\s+\(IWX_FIRST_AGG_TX_QUEUE \+ IWX_MAX_TID_COUNT - 1\)',reg)
legacy='--baseline' in sys.argv
body=fn('iwx_rm_sta')
test=r'''
int main(void){
 struct iwx_softc s={0};struct iwx_node n={0};
 s.sc_flags=IWX_FLAG_STA_ACTIVE;
 for(int i=2;i<=9;i++){ s.txq[i].qid=i;s.txq[i].tid=9-i;}
 mask=s.qenablemsk=1<<9;
 if(iwx_rm_sta(&s,&n)!=0||mask){puts("LAST_TXQ_STILL_OWNED");return 23;}
 for(int b=0;b<256;b++){
    mask=s.qenablemsk=b<<2;removed=0;
    assert(iwx_rm_sta(&s,&n)==0 && !mask && !s.qenablemsk && removed==1);
 }
 mask=s.qenablemsk=1<<9;fail=9;removed=0;
 assert(iwx_rm_sta(&s,&n)==EIO && !removed && mask==(1<<9));
'''
if not legacy:
    assert c.count('ax220_fault(sc);')==2
    assert 'if (sc->ax217.fw_dead)' in fn('iwx_send_cmd').split('idx = ring->cur;')[0]
    assert 'int qid = sc->aggqid[tid];' in fn('iwx_bgscan_done_task')
    assert 'ax220_held' in fn('iwx_init')
    body+=fn('ax220_fault')+fn('ax220_held')
    test+=r'''
 for(int k=0;k<3;k++){
    s.ax217.fw_dead=0;
    now+=1000000000ULL;
    ax220_fault(&s);ax220_fault(&s);
    assert(init==k+1 && s.ax217.fw_dead && s.ax217.leaving);
    assert(ax220_held(&s)==(k==2));
    assert(iwx_rm_sta(&s,&n)!=0 && !removed);
 }
 now+=61000000000ULL;assert(!ax220_held(&s));
 s.ax217.fw_dead=0;s.sc_flags=IWX_FLAG_SHUTDOWN;ax220_fault(&s);assert(init==3);
 s.ax217.fw_dead=0;s.sc_flags=IWX_FLAG_DETACHING;ax220_fault(&s);assert(init==3);
'''
test+='puts("RC4_STA=PASS 256 queue subsets, last Q, failure before REMOVE, IRQ coalescing, hold and expiry, stop/detach");return 0;}\n'
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'sta.c'
    p.write_text(pre+body+test)
    opt=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'] if sys.platform.startswith('linux') else []
    subprocess.run([('/usr/gcc/14/bin/gcc' if sys.platform.startswith('sunos') else 'gcc'),'-std=gnu99','-O1',*opt,str(p),'-o',d+'/sta'],check=True)
    subprocess.run([d+'/sta'],check=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
