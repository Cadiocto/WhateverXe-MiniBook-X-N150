"""Exercise the formatter bodies of archived illumos ipadm/libdhcpagent under Linux.
The numeric masks, ABI and IPC are local stubs. No Solaris commands, radio or server."""
from pathlib import Path
import tempfile,hashlib,sys,os,zipfile,subprocess
if not __debug__ or os.getuid()==0 or sys.platform!='linux':raise SystemExit(2)
kit,app=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
sys.path.insert(0,str(app))
import axio,telemetry
assert axio.V=='1.4.21 RUN217-RC5-TL76'
def fetch(name,file,digest):
    with zipfile.ZipFile(kit/name) as z:
        entries=[x for x in z.namelist() if x.endswith('/'+file)]
        assert len(entries)==1
        data=z.read(entries[0])
        assert hashlib.sha256(data).hexdigest()==digest
        return data.decode('utf-8')
ip=fetch('illumos-tl64.zip','ipadm.c','a0c9d94ce2ba3119af7ceabf8be2026eec2b1b82c3968d659ba6cd26e18bdc2b')
dh=fetch('illumos-tl66.zip','dhcpagent_util.c','e250a119be669fe1fbbb350b736e0175b7f2411579842626d5f2a6d4d790bdeb')
def body(text,name,end='\n}'):
    i=text.index(name)
    return text[i:text.index(end,i)+len(end)]+'\n'
src=r"""
#define _GNU_SOURCE
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned int uint_t;
typedef int boolean_t, DHCPSTATE;
enum { _B_FALSE, _B_TRUE };
enum { IA_UP=1, IA_UNNUMBERED=2, IA_PRIVATE=4, IA_TEMPORARY=8, IA_DEPRECATED=16 };
enum { BOUND=4, RENEWING=5, REBINDING=6, DHCP_NSTATES=13 };
enum { DHCP_IF_PRIMARY=1,DHCP_IF_BUSY=2,DHCP_IF_FAILED=4,DHCP_IF_V6=8,DHCP_IF_BOOTP=16 };
typedef struct {
    char *if_name;
    int if_state,if_sent,if_recv,if_bad_offers,if_dflags,if_began,if_lease,if_t1;
} dhcp_status_t;
typedef dhcp_status_t dhcp_ipc_reply_t;
#define DHCP_STATUS_VER1_SIZE sizeof(dhcp_status_t)
static dhcp_status_t *dhcp_ipc_get_data(dhcp_ipc_reply_t *r,size_t *s,void *unused) {
    *s=sizeof(*r);
    return r;
}
static const char *time_to_string(int value){return "local";}
"""
src+=body(ip,'typedef struct intf_mask','} fmask_t;')
src+='static void '+body(ip,'flags2str(uint64_t flags')
src+='\n'.join(line for line in dh.splitlines() if line.startswith('#define') and 'DHCP_STATUS_' in line)+'\n'
src+='const char *'+body(dh,'dhcp_state_to_string(DHCPSTATE state)')
src+='const char *'+body(dh,'dhcp_status_reply_to_string(dhcp_ipc_reply_t *reply)')
src+='int main(void){\n'+ip[ip.index('fmask_t cflags_mask[]'):ip.index('fmask_t type[]',ip.index('fmask_t cflags_mask[]'))]
src+=r"""
for(int cur=0;cur<32;cur++)for(int pers=0;pers<8;pers++){
    char now[16]={0},saved[16]={0};
    flags2str(cur,cflags_mask,_B_TRUE,now,sizeof(now));
    flags2str((pers&1)|((pers&2)?4:0)|((pers&4)?16:0),pflags_mask,_B_TRUE,saved,sizeof(saved));
    printf("MASK %s %s\n",now,saved);
}
for (int flag=0;flag<32;flag++){
    dhcp_status_t status={"iwx0",3,4,0,0,flag,0,0,0};
    printf("INFO %d %s",flag,dhcp_status_reply_to_string(&status));
}
return 0;
}
"""
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'fmt'
    subprocess.run(['cc','-std=c11','-Werror','-Wall','-x','c','-','-o',str(path)],input=src,text=True,check=True)
    records=subprocess.check_output([str(path)],text=True).splitlines()
masks=[];statuses=[]
for line in records:
    kind,i,s=line.split(maxsplit=2)
    if kind=='MASK':masks.append((i,s))
    elif kind=='INFO':statuses.append((int(i),s))
assert len(set(masks))==256 and len(statuses)==32
authorized=0
for cur,pers in masks:
    for flags,row in statuses:
        s=axio.decode('iwx0:disconnected:::::',f'iwx0/v4:dhcp:inaccessible:192.0.2.17/24:{cur}:{pers}',row,'','disabled','1-0-0-0')
        s.update(epoch=0,started_ns=0,port_valid=False,client_attached=True,
             carrier=False,interface_up=True,survey={'disabled':False},duplicate_flag=False,agent_id='synthetic',
             rcs={'dhcp':0,'addr':0,'routes':0})
        expect=cur=='U----' and pers=='U--' and flags in (0,1)
        assert s['config']=='dhcp' and s['lease']=='PRE_BOUND' and s['dhcp_sent']==4
        assert s['dhcp_recv']==0 and s['dhcp_bad']==0 and not s['ip']
        assert s['primary']==bool(flags&1) and s['client_busy']==bool(flags&2)
        assert s['client_unsafe']==bool(flags&28)
        admitted=axio.admission(s)=='boot_wait'
        assert expect==admitted,(cur,pers,flags,row,axio.admission(s))
        authorized+=admitted
        f=telemetry.flatten(s)
        assert f['addr_six'] and f['current_up_only']==(cur=='U----') and f['persistent_up_only']==(pers=='U--')
assert authorized==2
print('FORMAT76=PASS Linux fixture only. 256 mask pairs x 32 flag sets. 2 observation-only admissions. No native DHCP.')
