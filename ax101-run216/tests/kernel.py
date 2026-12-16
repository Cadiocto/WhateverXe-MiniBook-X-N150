"""Compile the production functions with deterministic sleep and DMA endpoints."""
import os,subprocess,sys,tempfile
from pathlib import Path
src=Path(sys.argv[1])/'src/ports/wifi'
code=(src/'iwx/build/if_iwx_illumos.c').read_text()
hdr=(src/'iwx/build/dev/pci/if_iwxvar.h').read_text()
glue=(src/'iwx/iwx_glue.c').read_text()
gld=(src/'iwm/iwm_gld.c').read_text()
def function(text,name):
    pos=text.index('\n'+name+'(')+1
    return text[pos:text.index('\n}',pos)+2]
old='uc_attempt' not in hdr
start=code.index('case IWX_ALIVE: {')
alive=code[start:code.index('case IWX_STATISTICS_NOTIFICATION:',start)]
st=hdr.index('struct iwx_ucode_status {')
c=r"""
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#define IWX_ALIVE 3
#define IWX_ALIVE_STATUS_OK 1
#define IWX_DEVICE_FAMILY_AX210 1
#define IWX_UCODE_TYPE_REGULAR 0
#define IWX_FLAG_DETACHING 1
#define IWX_FLAG_SHUTDOWN 2
#define IWX_FLAG_HW_ERR 4
#define IWX_FLAG_RFKILL 8
#define DEVNAME(s) "mock"
#define printf(...) ((void)0)
#define DPRINTF(x) ((void)0)
#define KASSERT(x) assert(x)
#define cold 0
#define splassert(x) ((void)0)
#define SEC_TO_NSEC(x) (x)
#define le32toh_ax(x) (x)
#undef le32toh
#define le32toh(x) le32toh_ax(x)
#define SYNC_RESP_STRUCT(x,p) ((x)=(void *)(p))
#define iwx_lookup_notif_ver(sc,g,id) version
#define iwx_rx_packet_payload_len(p) sz
#define wakeup(p) (woken++)
struct iwx_fw_sects {int a;};
struct device {int a;};
struct resp {struct {struct {uint32_t error_event_table_ptr, log_event_table_ptr;} dbg_ptrs;} lmac_data[2];
 struct {struct {uint32_t error_info_addr;} dbg_ptrs;} umac_data;
 uint32_t status; struct {uint32_t data[3];} sku_id;};
#define iwx_alive_resp_v4 resp
#define iwx_alive_resp_v5 resp
#define iwx_alive_resp_v6 resp
""" + hdr[st:hdr.index('};',st)+2]+r"""
struct iwx_softc {struct device dev; struct iwx_ucode_status sc_uc;
  struct {struct iwx_fw_sects fw_sects[1];} sc_fw;
  int sc_device_family,iml_dma,attached,sc_hw_may_dma,sc_dma_error,sc_flags; uint32_t sc_sku_id[3];};
static struct iwx_softc *device;
static int version,mode,woken,sleeps,releases,attempts,failstop;
static void notify(struct iwx_softc *sc,int ok,size_t sz){
 struct resp a={0},*pkt=&a;a.status=ok;
 switch(IWX_ALIVE){
"""+alive+r"""
 default:abort();}
}
static int tsleep_nsec(void *p,int n,const char *s,int t) {
 sleeps++;
 if(mode==2 || mode==3 || mode==4)notify(device,1,sizeof(struct resp));
 if(mode==3)notify(device,0,sizeof(struct resp));
 if(mode==5)notify(device,1,1);
 if(mode==6)notify(device,0,sizeof(struct resp));
 return mode==2||mode==3||mode==5||mode==6?0:EWOULDBLOCK;
}
static int iwx_ctxt_info_init(struct iwx_softc *sc,struct iwx_fw_sects *x){
 if(mode==1)notify(sc,1,sizeof(struct resp));
 return mode==7?ENOMEM:0;
}
#define iwx_ctxt_info_gen3_init iwx_ctxt_info_init
#define iwx_ctxt_info_free_paging(p) (++releases,0)
#define iwx_dma_contig_free(p) (++releases,mode==8?EIO:0)
#define iwx_ctxt_info_free_fw_img(p) (++releases,0)
int
"""+function(code,'iwx_load_firmware')+r"""
int main(void){
 int fail=0;
 for(version=4;version<=7;version++){
  for(mode=0;mode<8;mode++){
   struct iwx_softc x={0};device=&x;sleeps=woken=releases=0;
   int rc=iwx_load_firmware(&x);
   int ok=mode>=1 && mode<=4;
   if ((rc==0)!=ok || releases!=(ok?2:0) || (mode==1 && sleeps) ||
       (mode==3 && woken!=1))fail++;
   int before=woken;
   notify(&x,1,sizeof(struct resp));
   if(before!=woken)fail++;
  }
 }
 fprintf(stderr,"firmware scenarios=32 mismatches=%d\n",fail);
 return fail?1:0;
}
"""
def test(c,negative=False):
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'kernel.c';exe=Path(d)/'kernel'
        f.write_text(c)
        cc=[os.getenv('CC','cc'),'-std=gnu99','-O1','-Wall','-Werror','-Wno-unused-variable',
            '-Wno-unused-function','-Wno-unused-but-set-variable']
        if os.getenv('SAN'):
            cc+=['-fsanitize=undefined,address','-fno-pie','-no-pie']
        subprocess.run(cc+[str(f),'-o',str(exe)],check=True)
        assert subprocess.run([str(exe)]).returncode==int(negative)
test(c,old)
if old:
    print('NEGATIVE_RUN215=CAUGHT')
    sys.exit(0)
c=c[:c.index('int main(void)')]+r"""
static int iwx_preinit(struct iwx_softc *sc){
 attempts++;
 sc->sc_uc.uc_timeout++;
 sc->sc_hw_may_dma=failstop;
 return EWOULDBLOCK;
}
void
"""+function(code,'iwx_attach_hook')+r"""
#define IWM_PRIV_WPA_PSK "_wpa_psk"
#define IWM_PMK_LEN 32
#define MAC_PROP_PRIVATE 7
#define cmn_err(...) ((void)0)
#define n80211_giant_enter() (++locked)
#define n80211_giant_exit() (--locked)
static int locked,joins,controls;
#define iwm_il_join(a,b,c,d,e,f) (joins++,0)
#define ax216_control(a,b,c,d) (controls++,0)
typedef unsigned int uint_t;
""" + ''.join('int\n'+function(gld,n)+'\n' for n in ('iwm_hexdigit','iwm_hex2pmk','iwm_parse_bssid'))+r"""
int set(const char *name,const char *val,uint_t sz) {
 int err=0;
 switch(MAC_PROP_PRIVATE){
"""+gld.split('\niwm_m_setprop(')[1].split('case MAC_PROP_PRIVATE: {')[1].split('\n\tdefault:')[0].join(['case MAC_PROP_PRIVATE: {',''])+r"""
 default:abort();}
}
int main(void) {
 struct iwx_softc sc={0};
 iwx_attach_hook((struct device *)&sc);assert(attempts==2);
 for(int i=1;i<=16;i*=2) {
  memset(&sc,0,sizeof sc);sc.sc_flags=i&15;failstop=i==16;attempts=0;
  iwx_attach_hook((struct device *)&sc);assert(attempts==1);
 }
 char buf[180]={0};
 memset(buf,'a',64);
 strcpy(buf+64,":02:11:22:33:44:55:test");
 assert(!set(IWM_PRIV_WPA_PSK,buf,strlen(buf)+2));
 assert(joins==1);
 for(unsigned i=0;i<84;i++)assert(set(IWM_PRIV_WPA_PSK,buf,i)!=0);
 for(unsigned i=0;i<64;i++){buf[i]='z';assert(set(IWM_PRIV_WPA_PSK,buf,90));buf[i]='a';}
 buf[84]=0;assert(set(IWM_PRIV_WPA_PSK,buf,90));
 assert(set("_ax216_control","leave",5)==0);
 assert(set("_ax216_control","02:11:22:33:44:55:open",22)==0);
 assert(set("_ax216_control","bad",3)!=0);
 assert(set("_ax216_state","leave",5)!=0);
 assert(controls==2 && !locked && joins==1);
 for(int n=0;n<20000;n++){
  unsigned len=rand()%sizeof(buf);
  for(unsigned j=0;j<len;j++)buf[j]=rand()%128;
  (void)set(n%2?IWM_PRIV_WPA_PSK:"_ax216_control",buf,len);
  assert(!locked);
 }
 return 0;
}
"""
test(c)
stop=function(code,'iwx_stop_device')
assert stop.index('iwx_apm_stop(sc)')<stop.index('if (sc->sc_hw_may_dma)')<stop.index('iwx_dma_contig_free(&sc->iml_dma)')<stop.index('iwx_ctxt_info_free_paging(sc)')
for fn in ['iwx_ctxt_info_init','iwx_ctxt_info_gen3_init']:
    assert 'free' not in function(code,fn).split('/* Addresses published.')[1]
assert 'iwx_mr_fn' not in glue and 'ni->ni_port_valid' in glue
assert 'iwm_intr_disestablish' in function(glue,'iwx_il_free_hw')
print('FW_PREDICATE=PASS RETRY_BOUND=PASS PROPERTY_FUZZ=20000 STOP_ORDER=STATIC_PASS')
