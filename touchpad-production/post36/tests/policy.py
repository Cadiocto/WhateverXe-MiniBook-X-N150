"""Real devfsadm matcher, with di_* accessors for the observed minor.
Interpret only the exact FDI operators used by this package and the mouse branch.
No live system nodes, HAL daemon or X11 connection are opened."""
from pathlib import Path
import hashlib,sys,tempfile,subprocess as sp,xml.etree.ElementTree as ET
sys.path[:0]=['package','diagnostics']
import transaction as tx,collect
src=Path(sys.argv[1])/'usr/src'
dev=(src/'cmd/devfsadm/devfsadm.c').read_text()
hal=(src/'cmd/hal/hald/solaris/devinfo.c').read_text()
assert all(hal.index(key)<hal.index('di_search_and_merge (d, DEVICE_INFO_TYPE_PREPROBE)')
           for key in ['"solaris.devfs_path"','"info.solaris.driver"'])
driver=(src/'uts/intel/tp_iichid/tp_iichid.c').read_text()
assert driver.count('ddi_create_minor_node(')==1
assert 'ddi_create_minor_node(dip, "chuwipad", S_IFCHR,' in driver
assert '(minor_t)instance, DDI_NT_MOUSE, 0)' in driver
dacf=(src/'uts/intel/os/dacf.conf').read_text()
assert 'tp_iichid:' not in dacf and dacf.count('hid:internal_mouse')==2
assert 'q = q->q_next->q_nfsrv;' in (src/'uts/common/os/ddi.c').read_text()
spec,link=tx.RULES['etc/devlink.tab'].split('\t')
assert link=='chuwipad' and tx.RULES['etc/logindevperm'].split()==['/dev/vt/console_user','0600','/dev/chuwipad']
start=dev.index('static int\ndevlink_matches(')
matcher=dev[start:dev.index('\n}',start)+2]
c=r'''
#include <string.h>
#include <assert.h>
enum {DEVFSADM_SUCCESS,DEVFSADM_FAILURE,NAME,TYPE,ADDR,MINOR};
typedef struct selector {int key,arg; char* val; struct selector* next;} selector_list_t;
typedef struct {selector_list_t *selector;} devlinktab_list_t;
typedef char **di_minor_t;
typedef char *di_node_t;
#define di_node_name(n) (n)
#define di_minor_nodetype(m) (m)[0]
#define di_minor_name(m) (m)[1]
#define di_bus_addr(n) (n)
#define compare_field(a,b,c) DEVFSADM_FAILURE
''' +matcher+r'''
int main(void) {
    char *m[]={"ddi_mouse","chuwipad"};
    selector_list_t s[]={
'''
for i,key in enumerate(spec.split(';')):
    k,v=key.split('=')
    c+='{%s,0,"%s",%s},\n'%(k.upper(),v,'&s[%d]'%(i+1) if i<2 else 'NULL')
c+=r'''};
    devlinktab_list_t entry={s};
    assert(!devlink_matches(&entry,m,"XXXX0000"));
    assert(devlink_matches(&entry,m,"mouse"));
    m[1]="internal_mouse";assert(devlink_matches(&entry,m,"XXXX0000"));
    m[1]="chuwipad";m[0]="ddi_keyboard";assert(devlink_matches(&entry,m,"XXXX0000"));
}'''
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'matcher'
    sp.run(['cc','-x','c','-Wall','-Werror','-o',exe,'-'],input=c,text=True,check=True)
    sp.run([exe],check=True)
path='/pci@0,0/pci8086,54eb@15,3/i2cnex@chuwii2c3/i2cnex@0/XXXX0000@0,2c'
def apply(node,props):
    for x in node:
        k=x.get('key')
        if x.tag=='match':
            if ('string' in x.attrib and props.get(k)==x.get('string')) or (
                    'contains' in x.attrib and x.get('contains') in props.get(k,[])):
                apply(x,props)
        elif x.tag=='append' and x.get('type')=='strlist':
            props.setdefault(k,[]).append(x.text)
        else:
            assert x.tag=='merge' and x.get('type')=='string',x.attrib
            props[k]=x.text
rule=ET.parse('package/chuwipad.fdi').find('device')
def session(usb):
    pad={'info.solaris.driver':'tp_iichid','solaris.devfs_path':path}
    hid={'info.solaris.driver':'hid','input.device':'/dev/usb/hid0','info.capabilities':['input.mouse']}
    devices=[pad]+([hid] if usb else [])+[{'info.solaris.driver':d,'solaris.devfs_path':p}
        for d,p in [('consms',path),('tp_iichid',path+'1'),('hid',path)]]
    effective=[]
    for obj in devices:
        orig=repr(obj)
        apply(rule,obj)
        if obj is not pad:assert repr(obj)==orig
        if 'input.mouse' not in obj.get('info.capabilities',[]):continue
        if obj is pad:
            assert obj['input.x11_driver']=='mouse' and obj['input.x11_options.Protocol']=='VUID'
            assert obj['input.device']=='/dev/'+link and 'input.x11_options.StreamsModule' not in obj
        if len(sys.argv)>2:
            stock=ET.parse(sys.argv[2]).find(".//match[@contains='input.mouse']")
            obj['/org/freedesktop/Hal/devices/computer:system.kernel.name']='SunOS'
            apply([stock],obj)
            assert obj['input.x11_driver']=='mouse'
            assert obj.get('input.x11_options.StreamsModule')==('usbms' if obj is hid else None)
        effective.append(obj['input.device'])
    assert effective==['/dev/chuwipad']+(['/dev/usb/hid0'] if usb else [])
for present in [False,True,False,True]:session(present)
assert collect.syscall([])==''
script=collect.syscall([(123,4),(123,5)])
assert 'arg0 == 4' in script and 'arg0 == 5' in script
for s in [script]+[f.read_text() for f in Path('diagnostics').glob('*.d')]:
    assert '%llu' not in s and 'tick-30s' in s
assert hashlib.sha256(bytes.fromhex(Path('tests/layout.hex').read_text())).hexdigest()=='f10d3395fce4e4b7ee3718623f52df1ff7176634f5f918ff5abfd7c55172f599'
print('PASS pinned devlink_matches, direct-only, FDI target / unrelated / USB sessions, diagnostic templates, golden fixture')
