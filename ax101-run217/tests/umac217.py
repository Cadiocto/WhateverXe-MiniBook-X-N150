"""Execute the actual v14 command builder used by Intel API 77 (request v15).
Only the allocator, probe template, and command sink are replaced.
The module source is compiled with the exact production types and bit fields."""
from pathlib import Path
import tempfile,subprocess,shlex,sys
src=Path('build/if_iwx_illumos.c')
c=src.read_text()
v=c[c.index('\nint\niwx_umac_scan_v14('):c.index('\nint\niwx_umac_scan_v17(')]
allowed=c[c.index('if (sc->ax217.state == AX_BUSY &&\n\t    (!isset'):].split('return EOPNOTSUPP;')[0]+'return EOPNOTSUPP;'
stmt=r'''
#include "build/if_iwx_illumos.c"
#undef malloc
#undef free
static struct iwx_softc device217;
static struct iwx_scan_req_umac_v14 buffer217;
static int hinted217;
static int failure217, releases217, count217, background217;
_Static_assert(sizeof(struct iwx_scan_req_umac_v14)==sizeof(struct iwx_scan_req_umac_v17), "layout");
_Static_assert(sizeof(struct iwx_scan_general_params_v10)==sizeof(struct iwx_scan_general_params_v11), "timings");
#define require(x) do { if (!(x)) __builtin_trap(); } while(0)
static int verify217(struct iwx_host_cmd *h) {
 struct iwx_scan_req_umac_v14 *cmd=(void*)h->data[0];
 struct iwx_scan_req_params_v14 *q=&cmd->scan_params;
 struct iwx_scan_general_params_v10 *p=&q->general_params;
 require(h->id==IWX_WIDE_ID(IWX_LONG_GROUP,IWX_SCAN_REQ_UMAC));
 require(h->len[0]==sizeof(*cmd) && le32toh(cmd->uid)==device217.ax217.wire_uid);
 require(!!(h->flags & IWX_CMD_ASYNC)==background217);
 require(!!(p->flags & IWX_UMAC_SCAN_GEN_FLAGS_V2_FORCE_PASSIVE)==background217);
 require(p->flags & IWX_UMAC_SCAN_GEN_FLAGS_V2_PASS_ALL);
 require(q->periodic_params.schedule[0].iter_count==1);
 if (hinted217){require(q->channel_params.count==1 && q->channel_params.channel_config[0].v2.channel_num==36);} else {
 require(q->channel_params.count==3);
 require(q->channel_params.channel_config[0].v2.channel_num==1);
 require(q->channel_params.channel_config[1].v2.channel_num==36);
 require(q->channel_params.channel_config[2].v2.channel_num==100);
 }
 require(q->probe_params.direct_scan[0].len==(background217 ? 0 : 4));
 for(int i=0;i<2;i++){
  require(p->passive_dwell[i]==110 && p->active_dwell[i]==10);
  require(p->max_out_of_time[i]==(background217 ? 120 : 0));
  require(p->suspend_time[i]==(background217 ? 120 : 0));
 }
 count217++;
 return failure217==3 ? EIO : 0;
}
#define malloc(size,foo,flags) ((failure217==1)?NULL:&buffer217)
#define free(p,foo,n) do { releases217++; } while(0)
#define iwx_send_cmd(sc,hcmd) verify217(hcmd)
#define iwx_fill_probe_req(sc,preq) ((failure217==2)?EINVAL:0)
#define gethrtime() 5000000000ULL
#define iwx_umac_scan_v14 under_test217
'''
# Keep reservation, EBUSY and the entire unwind exactly as built. A free
# descriptor is outside this test. Any attempt to touch its DMA must fail.
start=c.index('\nint\niwx_send_cmd(')
ring=c[start:c.index('txdata->cmd_state = IWX_CMD_SLOT_PENDING;',start)]
ring+='__builtin_trap();\n'+c[c.index(' out:\n',start):c.index('\n}',start)+2]
ring=r'''
#undef free
#undef splnet
#undef splx
#undef bus_dmamap_sync
#undef bus_dmamap_unload
#undef m_freem
#undef iwx_send_cmd
#define splnet() 0
#define splx(s) ((void)(s))
#define free(...) __builtin_trap()
#define m_freem(...) __builtin_trap()
#define bus_dmamap_sync(...) __builtin_trap()
#define bus_dmamap_unload(...) (__builtin_trap(),0)
#define iwx_send_cmd ring_under_test217
'''+ring+r'''
static void busy_slot217(void){
 struct iwx_softc *sc=&device217;
 struct iwx_tx_ring *r=&sc->txq[IWX_DQA_CMD_QUEUE];
 static struct iwx_tfh_tfd desc[IWX_TX_RING_COUNT];
 static struct iwx_device_cmd cmds[IWX_TX_RING_COUNT];
 static __typeof__(*r->data[0].map) map;
 struct iwx_host_cmd h={0};
 r->desc=desc;r->cmd=cmds;
 for(int k=0;k<IWX_TX_RING_COUNT;k++){
  struct iwx_tx_data *d=&r->data[k];
  r->cur=k;
  d->cmd_state=IWX_CMD_SLOT_PENDING;
  d->cmd_waiter=1;d->cmd_error=EINTR;
  d->map=&map;map.dm_bound=k%2;
  require(ring_under_test217(sc,&h)==EBUSY);
  require(d->cmd_state==IWX_CMD_SLOT_PENDING && d->cmd_waiter==1);
  require(d->cmd_error==EINTR && d->map==&map && map.dm_bound==k%2);
  require(!sc->ax217.published && r->cur==k && !r->queued);
 }
}
'''
suffix=r'''
static int command_ready(struct iwx_softc *sc,int version){
 '''+allowed+r'''
 return 0;
}
int main(void){
 require(IWX_UCODE_TLV_CAPA_UMAC_SCAN==2);
 struct iwx_softc *s=&device217;
 struct ieee80211com *ic=&s->sc_ic;
 s->sc_capa_n_scan_channels=67;
 s->ax217.state=AX_BUSY;
 require(command_ready(s,15)!=0);
 setbit(s->sc_enabled_capa,IWX_UCODE_TLV_CAPA_UMAC_SCAN);
 require(!command_ready(s,15) && command_ready(s,255)!=0);
 setbit(s->sc_ucode_api,IWX_UCODE_TLV_API_SCAN_EXT_CHAN_VER);
 ic->ic_des_esslen=4;
 ic->ic_channels[1].ic_flags=IEEE80211_CHAN_2GHZ;
 ic->ic_channels[1].ic_freq=2412;
 ic->ic_channels[36].ic_flags=IEEE80211_CHAN_5GHZ;
 ic->ic_channels[36].ic_freq=5180;
 ic->ic_channels[100].ic_flags=IEEE80211_CHAN_5GHZ|IEEE80211_CHAN_PASSIVE;
 ic->ic_channels[100].ic_freq=5500;
 for(int k=0;k<20000;k++){
  int r;
  s->ax217.wire_uid=(k/8)%4;
  failure217=k%4;
  background217=(k/4)%2;
  s->ax217.state=background217?AX_BUSY:AX_IDLE;
  __builtin_memset(&buffer217,0,sizeof(buffer217));
  r=under_test217(s,background217);
  require(r==(failure217==1?ENOMEM:failure217==2?EINVAL:failure217==3?EIO:0));
  require(ic->ic_des_esslen==4);
 }
 busy_slot217();
 require(count217==10000 && releases217==15000);
 failure217=background217=0;s->ax217.state=AX_IDLE;
 s->ax217.fast=hinted217=1;s->ax217.hint[0].seen=1;s->ax217.hint[0].channel=36;
 require(!under_test217(s,0) && s->ax217.hint_hits==1);
 hinted217=0;require(!under_test217(s,0) && !s->ax217.fast);
 return 0;
}
'''
cmd=shlex.split(next(l for l in Path(sys.argv[1]).read_text().splitlines() if l.startswith('gcc ') and l.endswith('build/if_iwx_illumos.c')))
cmd=[x for x in cmd[:cmd.index('-o')] if not x.startswith('-mindirect-branch') and x!='-fsyntax-only']
with tempfile.TemporaryDirectory() as td:
    t=Path(td)
    code=t/'unit.c'
    net=Path('../net80211/orig/ieee80211.c').read_text()
    i=net.index('u_int\nieee80211_mhz2ieee(')
    code.write_text(stmt+net[i:net.index('\n}',i)+2]+v+ring+suffix)
    subprocess.run(cmd+['-I.','-O1','-mstack-protector-guard-reg=fs','-ffunction-sections','-fdata-sections',str(code),'-o',str(t/'test.o')],check=True)
    subprocess.run(['gcc','-no-pie','-Wl,--gc-sections',str(t/'test.o'),'-o',str(t/'test')],check=True)
    subprocess.run([str(t/'test')],check=True)
print('TL14 command ring occupied slots PASS')
print('UMAC ABI PASS 20000 TX-command builds, allocator/probe/send failures; home=120 out=120 active=10 passive=110')
