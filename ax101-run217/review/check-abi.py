"""Independent host harness. No BE, system dladm calls, real WLAN or root access."""
import ctypes as C,sys,hashlib,subprocess,tempfile,os
from pathlib import Path
from unittest.mock import patch
src=Path(sys.argv[1]).resolve()
h=Path(sys.argv[2]).resolve()
sys.path[:0]=[str(src/'app'),str(src/'update')]
import update,survey,priv
def source(file,expected):
    b=(h/file).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==expected
    return b.decode()
def cut(s,a,b):
    return s[s.index(a):s.index(b,s.index(a))]
def cc(code,binary,opts):
    subprocess.run(['gcc','-std=c11','-O1','-Wall','-Werror','-x','c','-',*opts,'-o',binary],
                   input=code.encode(),check=True)
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)
    # Execute illumos print_be_nodes unmodified with the values supplied by the fixture.
    be=source('cmd/beadm/beadm.c','8d5b7055d73a73a5e7ebec826ea80a50329555e0')
    c=r'''
#include <stdio.h>
#include <time.h>
#include <string.h>
#include <stdlib.h>
#define DT_BUF_LEN 64
#define uint64_t unsigned long long
typedef int boolean_t;
struct hdr_info {struct {int width;} cols[6];};
typedef struct snap {struct snap *be_next_snapshot; uint64_t be_snapshot_space_used;} be_snapshot_list_t;
typedef struct node {
    char *be_node_name, *be_mntpt,*be_uuid_str,*be_policy_type;
    struct node *be_next_node;
    int be_active,be_active_next,be_global_active,be_mounted,be_active_on_boot;
    uint64_t be_space_used;
    time_t be_node_creation;
    be_snapshot_list_t *be_node_snapshots;
} be_node_list_t;
static void nicenum(uint64_t ignored, char *s, size_t n){*s=0;}
'''
    c+=cut(be,'static void\nprint_be_nodes(', '\n}\n')+'\n}\n'
    c+=r'''
int main(int argc,char **argv){
  int flags=atoi(argv[2]);
  be_node_list_t node={.be_node_name=argv[1], .be_uuid_str="demo-uuid",
    .be_mntpt="/",.be_policy_type="static",.be_space_used=16384,.be_node_creation=1,
    .be_global_active=!(flags&8),.be_active=!!(flags&1),.be_active_on_boot=!!(flags&2),.be_active_next=!!(flags&4)};
  print_be_nodes(argv[1],1,NULL,&node);
  return 0;
}
'''
    binary=path/'formatter'
    cc(c,binary,[])
    name='ax101-pre-217rc5-'+'00'*6
    for flags,seen in [(i,name) for i in range(16)]+[(0,'ax101-pre-217rc3-'+'00'*6)]:
        value=subprocess.check_output([binary,seen,str(flags)])
        with patch.object(update.os,'urandom',return_value=b'\0'*6),patch.object(update.subprocess,'run') as create,patch.object(update.subprocess,'check_output',return_value=value) as listing:
            try: accepted=update.backup_be()==name
            except RuntimeError as err:
                assert 'cannot confirm inactive BE' in str(err)
                accepted=False
            assert create.call_args.args[0]==['/usr/sbin/beadm','create',name]
            assert listing.call_args.args[0]==['/usr/sbin/beadm','list','-H',name]
            assert accepted==(flags==0 and seen==name), (flags,value)
    print('BE_FORMAT=PASS exact illumos print_be_nodes, 16 flag combinations and mismatched RC3 name, fake BE data. No zfs/beadm mutation.')
    # Same C record types, strict pointer widths, simulated calls, real ctypes marshalling.
    header=source('lib/libdladm/common/libdlwlan.h','2176910d354b54ad0f63fdf506e94be5238e1588')
    c='#include <stdint.h>\n#include <assert.h>\n#include <string.h>\n#include <stdio.h>\ntypedef unsigned int uint_t;\n'
    c+=cut(header,'#define\tDLADM_WLAN_MAX_ESSID_LEN','typedef struct dladm_wlan_ess {')
    c+=cut(header,'typedef enum {\n\tDLADM_WLAN_SECMODE_NONE','} dladm_wlan_attr_t;')+'} dladm_wlan_attr_t;\n'
    c+=r'''
static void *H=(void *)(uintptr_t)0x123450001111ULL;
static uint32_t seq=UINT32_MAX;
static int opened, closed, commands;
int dladm_open(void **p){assert(p);*p=H;opened++;return 0;}
int dladm_name2info(void *p,char *n,uint32_t *link,void *a,void *b,void *c){
   assert(p==H && !strcmp(n,"iwx0") && !a && !b && !c);*link=420;return 0;
}
int dladm_get_linkprop(void *p,uint32_t link,int type,const char *name,char **vals,uint_t *count){
   assert(p==H && link==420 && type==1 && *count==1);
   char buf[128]={0};
   if(!strcmp(name,"_ax217_scan"))
     snprintf(buf,sizeof(buf),"1-%u-2-48-1-0-700-1",seq);
   else {
     int id=-1;
     assert(sscanf(name,"_ax217_ap%d",&id)==1 && id>=0 && id<48);
     snprintf(buf,sizeof(buf),"%u-36-5180-81-1-0200000000%02x",seq,id);
     size_t k=strlen(buf);
     for(int j=0;j<32;j++){buf[k+2*j]='4';buf[k+2*j+1]='1';}
   }
   memcpy(*vals,buf,sizeof(buf));
   return 0;
}
int dladm_set_linkprop(void *p,uint32_t link,const char *n,char **v,uint_t count,uint_t flags){
   assert(p==H && link==420 && count==1 && flags==1);
   assert(!strcmp(n,"_ax217_action") && !strcmp(*v,"v1-start"));
   commands++;seq++;return 0;
}
int dladm_wlan_scan(void *p,uint32_t link,void *arg,int (*cb)(void *,dladm_wlan_attr_t *)){
   assert(p==H && link==420 && !arg);
   dladm_wlan_attr_t ap={.wa_valid=0x1ff,.wa_bsstype=DLADM_WLAN_BSSTYPE_BSS,
     .wa_strength=DLADM_WLAN_STRENGTH_GOOD,.wa_secmode=DLADM_WLAN_SECMODE_WPA};
   ap.wa_bssid.wb_bytes[0]=2;
   for(int i=0;i<2;i++){
      strcpy(ap.wa_essid.we_bytes,i ? "Network 2" : "Network 5");
      ap.wa_bssid.wb_bytes[5]=i;
      ap.wa_channel=i?1:36;
      ap.wa_mode=i?DLADM_WLAN_MODE_80211GN:DLADM_WLAN_MODE_80211AN;
      if (!cb(arg,&ap)) break;
   }
   return 0;
}
void dladm_close(void *p){assert(p==H);closed++;}
int ledger(void){assert(opened==closed && commands==100);return opened;}
'''
    binary=path/'fixture.so'
    cc(c,binary,['-fPIC','-shared'])
    lib=C.CDLL(str(binary))
    with patch.object(C,'CDLL',return_value=lib):
        for i in range(100):
            r=survey.scan(priv.setprop)
            assert r['rc']==0 and r['seq']==i and r['full'] and len(r['aps'])==48
            assert all(len(a['net'][0])==32 and a['band']==5 and a['strength']==81 for a in r['aps'])
            a,b=survey.foreground(lambda:False)['aps']
            assert a['freq']==5180 and b['freq']==2412 and b['net'][2]=='wpa'
    print('CTYPES_MARSHAL=PASS mock libdladm, 100 survey + foreground calls, sequence wrap, 4800 records, open/close',lib.ledger())
