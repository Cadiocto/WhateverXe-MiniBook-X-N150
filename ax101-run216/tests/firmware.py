"""Read-only API77 replay of the actual C parser. OS and allocator are test doubles.
No hardware, module loading, firmware output or real device writes."""
import hashlib,os,re,subprocess,sys,tempfile
from pathlib import Path
src=Path(sys.argv[1])/'src/ports/wifi/iwx/build'
image=Path(sys.argv[2]).resolve()
assert hashlib.sha256(image.read_bytes()).hexdigest()=='bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8'
code=(src/'if_iwx_illumos.c').read_text()
reg=(src/'dev/pci/if_iwxreg.h').read_text()
var=(src/'dev/pci/if_iwxvar.h').read_text()
def fn(name,typ='int'):
    i=code.index('\n'+name+'(')
    return typ+code[i:code.index('\n}',i)+2]+'\n'
def struct(name):
    i=reg.index('\nstruct iwx_'+name+' {')
    return reg[i:reg.index(';',reg.index('\n}',i))+1]+'\n'
old='--baseline' in sys.argv
c=r"""
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
#include <stdbool.h>
#define __packed __attribute__((packed))
#define howmany(x,y) (((x)+(y)-1)/(y))
#define nitems(a) (sizeof(a)/sizeof((a)[0]))
#define roundup(a,b) (howmany(a,b)*(b))
#define NBBY 8
#define KASSERT(x) assert(x)
#define DPRINTF(x) ((void)0)
#define DEVNAME(x) "mock"
#define IFF_DEBUG 1
#define IWX_FW_DBG_TRIGGER_MAX 20
#define IWX_DEVICE_FAMILY_AX210 2
#define IWX_DEVICE_FAMILY_22000 1
#define IWX_ERROR_EVENT_TABLE_LMAC1 1
#define IWX_ERROR_EVENT_TABLE_UMAC 4
#define setbit(p,i) do {assert((size_t)(i)<8*sizeof(p)); (p)[(i)/8]|=1U<<((i)%8);}while(0)
"""
for k in ('IWX_UCODE_TLV_FLAGS_PAN','IWX_MAX_DRAM_ENTRY','IWX_NUM_UCODE_TLV_API','IWX_NUM_UCODE_TLV_CAPA','IWX_FW_DBG_CONF_MAX','IWX_TLV_UCODE_MAGIC','IWX_CPU1_CPU2_SEPARATOR_SECTION','IWX_PAGING_SEPARATOR_SECTION','IWX_SCAN_OFFLOAD_PROBE_REQ_SIZE','IWX_UCODE_MAJOR','IWX_UCODE_MINOR','IWX_UCODE_API'):
    c+=re.search(r'^#define '+k+r'\b.*',reg,re.M)[0]+'\n'
c+=reg[reg.index('#define IWX_UCODE_TLV_PROBE_MAX_LEN'):reg.index('struct iwx_ucode_tlv {')]
for s in ('ucode_tlv','ucode_api','ucode_capa','tlv_ucode_header','tlv_calib_ctrl','fw_cipher_scheme','fw_cscheme_list','lmac_debug_addrs','umac_debug_addrs','fw_dbg_reg_op','fw_dbg_dest_tlv_v1','fw_dbg_conf_hcmd','fw_dbg_conf_tlv','fw_cmd_version','sku_id','pnvm_section'):
    c+=struct(s)
c+=var[var.index('#define IWX_UCODE_SECT_MAX'):var.index('struct iwx_nvm_data {')]
c+=var[var.index('struct iwx_ucode_status {'):var.index('#define IWX_ERROR_EVENT_TABLE_LMAC1')]
c+='struct ieee80211com {struct {int if_flags;} ic_if;};\nstruct iwx_softc {struct ieee80211com sc_ic; struct iwx_fw_info sc_fw; const char *sc_fwname; int sc_device_family; uint32_t sc_sku_id[3],sc_hw_rev,sc_hw_rf_id,sc_pnvm_ver;\n'
c+=var[var.index('struct iwx_ucode_status sc_uc;'):var.index('int sc_rate_n_flags_version;')]
c+=var[var.index('int sc_fw_phy_config;'):var.index(';',var.index('struct iwx_tlv_calib_ctrl sc_default_calib'))+1]+'};\n'
c+=r"""
static int live,fail_at,calls,wakes,reads;
static size_t input_size;
static unsigned char in[2000000];
static void *request(size_t n) {
 if (++calls==fail_at) return NULL;
 assert(n>0 && n<=sizeof(in));
 void *p=calloc(1,n); assert(p);live++;return p;
}
static void release(void *p){if(p){live--;free(p);}}
static int loadfirmware(const char *s,unsigned char **d,size_t *sz){
 reads++; *d=request(input_size);if(!*d)return ENOMEM;
 *sz=input_size;memcpy(*d,in,*sz);return 0;
}
#define malloc(n,...) request(n)
#define free(p,...) release(p)
#define printf(...) ((void)0)
#define wakeup(p) (wakes++)
#define tsleep_nsec(p,...) ((struct iwx_fw_info *)(p))->fw_status=IWX_FW_STATUS_DONE
"""
c+=fn('iwx_store_cscheme')+fn('iwx_fw_version_str','void')
c+=code[code.index('\nint\niwx_firmware_store_section('):code.index('\nuint32_t\niwx_prph_addr_mask(')]
if not old:
    c+=fn('iwx_apply_debug_destination')
    c+=r"""
#define le32_to_cpup(p) (*(p))
#define le16_to_cpup(p) (*(p))
#define IWX_CSR_HW_REV_TYPE(n) (n)
#define IWX_CSR_HW_RFID_TYPE(n) (n)
static int setup_rc;
#define iwx_pnvm_setup(a,b,c,d) (setup_rc)
#define iwx_ctxt_info_gen3_set_pnvm(a) ((void)0)
"""
    c+=fn('iwx_pnvm_handle_section')+fn('iwx_pnvm_parse')
c+='#undef printf\n'
c+=r"""
static struct iwx_softc sc;
static int parse(size_t n,int failure) {
 memset(&sc,0,sizeof(sc));sc.sc_device_family=IWX_DEVICE_FAMILY_AX210;
 calls=wakes=reads=0;fail_at=failure;input_size=n;
 int rc=iwx_read_firmware(&sc);
 assert(wakes==1 && reads==1);
 if (rc) {
  assert(sc.sc_fw.fw_status==IWX_FW_STATUS_NONE && !live);
  assert(!sc.sc_fw.fw_rawdata && !sc.sc_fw.iml && !sc.sc_fw.pnvm);
 } else {
  assert(sc.sc_fw.fw_status==IWX_FW_STATUS_DONE);
  assert(!iwx_read_firmware(&sc) && reads==1);
 }
 return rc;
}
static void reset(void){iwx_fw_info_free(&sc.sc_fw);assert(!live);}
static void wr(unsigned char *p,uint32_t v){memcpy(p,&v,4);}
static size_t add(size_t p,unsigned k,unsigned n,unsigned v){
 assert(p+8+roundup(n,4)<sizeof(in));
 wr(in+p,k);wr(in+p+4,n);memset(in+p+8,0,roundup(n,4)+4);
 if(n>=4)wr(in+p+8,v);
 return p+8+roundup(n,4);
}
int main(int argc,char **argv){
 FILE *f=fopen(argv[1],"rb");assert(f);
 size_t n=fread(in,1,sizeof(in),f);fclose(f);assert(n==1500532);
 assert(sizeof(struct iwx_tlv_ucode_header)==88);
 assert(!parse(n,0));assert(sc.sc_fw.iml_len==13944 && sc.sc_fw.fw_sects[0].fw_count==52);
 assert(!sc.sc_fw.dbg_dest_tlv_v1 && !sc.sc_fw.pnvm);
 uint32_t api[4]={0},capa[5]={0};
 for(size_t p=88;p<n;){
  uint32_t row[4];memcpy(row,in+p,8);
  if(row[0]==29||row[0]==30){
   memcpy(row+2,in+p+8,8);
   assert(row[2]<(row[0]==29?4:5));(row[0]==29?api:capa)[row[2]]|=row[3];
  }
  p+=8+roundup(row[1],4);
 }
 assert(!memcmp(api,sc.sc_ucode_api,16)&&!memcmp(capa,sc.sc_enabled_capa,20));
 reset();
"""
if old:
    c+=r"""
 assert(!parse(add(n,38,1,0),0));printf("OLD short destination accepted, count=%d\n",sc.sc_fw.n_dest_reg);reset();
 assert(!parse(add(n,38,22+22*12,0),0));assert(sc.sc_fw.n_dest_reg!=22);
 printf("OLD count for 22 register records=%d\n",sc.sc_fw.n_dest_reg);reset();
 assert(!parse(add(n,31,4,0xffffffffU),0));printf("OLD signed scan limit accepted=%d\n",sc.sc_capa_n_scan_channels);reset();
 assert(!parse(add(n,6,4,0xffffffffU),0));printf("OLD signed probe limit accepted=%d\n",sc.sc_capa_max_probe_len);reset();
 assert(!parse(88,0));reset();printf("OLD empty body accepted\n");
 return 0;}
"""
else:
    c+=r"""
 printf("API77 full production parser: 52 sections, exact 128+160 bits, cache PASS\n");
 assert(iwx_apply_debug_destination(&sc)==ENOTSUP);
 for(int j=1;j<=2;j++) assert(parse(n,j)==ENOMEM);
 size_t pn=add(n,74,16,1);
 assert(parse(pn,3)==ENOMEM); assert(!parse(pn,0));reset();
 assert(parse(1,0)==EINVAL && parse(88,0)==EINVAL && parse(n-1,0)==EINVAL);
 assert(parse(n+1,0)==EINVAL && parse(n+7,0)==EINVAL);
 unsigned ks[]={38,39,48,52,74,19,29,30,31,6};
 for(unsigned k=0;k<nitems(ks);k++)
  for(int len=0;len<4;len++)assert(parse(add(n,ks[k],len,0),0));
 for(int len=4;len<320;len++)assert(parse(add(n,38,len,0),0)==EINVAL);
 assert(parse(add(n,39,8,0),0)==EINVAL);
 assert(parse(add(n,6,4,0xffffffffU),0)==EINVAL);
 assert(parse(add(n,31,4,0xffffffffU),0)==ERANGE);
 assert(parse(add(n,52,8,0),0)==EINVAL);
 assert(parse(add(n,48,5,0),0)==EINVAL);
 assert(parse(add(n,30,8,5),0)==EINVAL);
 assert(parse(add(n,29,8,4),0)==EINVAL);
 assert(parse(add(n,29,8,0xffffffffU),0)==EINVAL);
 for(unsigned k=29;k<=30;k++){
  size_t end=add(n,k,8,k==29?3:4);wr(in+n+12,0x80000000U);
  assert(!parse(end,0));assert(k==29?(sc.sc_ucode_api[15]&128):(sc.sc_enabled_capa[19]&128));reset();
 }
 assert(parse(add(n,19,4,0),0)==EINVAL);
 size_t p=88;
 for(int k=0;k<65;k++)p=add(p,19,8,1);
 p=add(p,19,8,0xffffcccc);p=add(p,19,8,2);p=add(p,19,8,0xaaaabbbb);p=add(p,19,8,3);
 p=add(p,52,8,1);
 assert(parse(p,0)==EINVAL);
 puts("TL09 short/oversized debug, shifted fields unreachable, section shape, malformed lengths, indices, allocation unwind PASS");
 sc.sc_fw.fw_status=IWX_FW_STATUS_INPROGRESS;reads=0;
 assert(iwx_read_firmware(&sc)==0 && !reads);
 memset(&sc,0,sizeof(sc));fail_at=0;
 p=add(0,64,4,0);assert(iwx_pnvm_parse(&sc,in,p)==EINVAL);
 p=add(0,64,12,0);p=add(p,58,4,0);
 assert(iwx_pnvm_parse(&sc,in,add(p,19,1,0))==EINVAL);
 size_t end=add(p,19,8,0);fail_at=1;calls=0;
 assert(iwx_pnvm_parse(&sc,in,end)==ENOMEM && !live);
 fail_at=0;setup_rc=0;assert(!iwx_pnvm_parse(&sc,in,end)&&!live);
 puts("PNVM bounds, allocation failure and success (mock DMA) PASS");
 return 0;}
"""
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/'firmware.c';p.write_text(c);exe=p.with_suffix('')
    flags=[] if old else ['-fsanitize=address,undefined','-fno-sanitize-recover=all']
    subprocess.run(['gcc','-std=gnu17','-g','-O1','-Wall','-Werror','-Wno-unused-but-set-variable','-no-pie','-fno-pie',*flags,str(p),'-o',str(exe)],check=True)
    subprocess.run([exe,image],check=True)
