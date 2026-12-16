"""Extract actual STREAMS and Xorg functions and mock only their execution environments."""
from pathlib import Path
import sys, subprocess as sp, hashlib
driver,mode,src=sys.argv[1:]
source=Path(src)
x=Path(driver).resolve()
code=sp.check_output(['python3','tests/extract.py',x],cwd='../post36',text=True)
def sub(a,b):
    global code
    assert code.count(a)==1,a
    code=code.replace(a,b)
sub(',VUIDGWHEELCOUNT,VUIDSWHEELSTATE','')
sub(code[code.index('typedef struct {int vers,id,stateflags;'):code.index('typedef struct mb')],
    '#include <sys/vuid_wheel.h>\nstatic Firm_event queue[8];\nstatic int tail,capture,wheels;\n')
sub('wheel_state ti_wheel_state;', 'uint32_t ti_wheel_flags;uint64_t ti_wheel_epoch,ti_seen_epoch;')
sub('TP_IICHID_STREAM_WHEELS 0','TP_IICHID_STREAM_WHEELS 1')
sub('k==1?1:0','k==1||k==2?1:0')
sub('VUIDSWHEELSTATE,0,NULL,0),ENOTTY','VUIDSWHEELSTATE,0,NULL,0),EINVAL')
sub('        if(e.id==BUT(1)', '''        if(capture){assert(tail<8);queue[tail++]=e;}
        if(e.id==0x7800){
            assert(e.pair_type==FE_PAIR_NONE&&!e.pair&&!held&&depth<high);
            assert(e.value&&abs(e.value)<=3&&VUID_WHEEL_GETDELTA(e.value)==e.value);
            wheels++;
        }else if(e.id==BUT(1)''')
sub('int main(void){','static void regression(void){')
sub('#define DTRACE_PROBE3(...)', '''static int blocked;
#define DTRACE_PROBE3(name,...) do { if (!strcmp(#name, "chuwi__suppress")) blocked++; } while(0)''')
sub('state.ti_pressure>2000000','state.ti_pressure>=1000000&&blocked>=750000')
driver_text=(x/'tp_iichid.c').read_text()
def actual(name):
    key='tp_iichid_'+name+'('
    pos=driver_text.index('\n'+(' ' if '\n '+key in driver_text else '')+key)
    return driver_text[driver_text.rindex('\n',0,pos)+1:driver_text.index('\n}',pos)+2]+'\n'
sub('enum {M_DATA,', '#define SO_MREADON 4\n#define DTRACE_PROBE5(...)\nenum {M_READ=98};\nenum {M_DATA,')
sub('s->so_flags==3', 's->so_flags==(3|SO_MREADON)')
sub('uint32_t ti_wheel_flags;', 'uint64_t ti_polls,ti_mreads,ti_tap_seen,ti_tap_since,ti_tap_empty;int ti_tap_down,ti_poll_stopping;uint32_t ti_wheel_flags;')
sub('static void tp_iichid_poll_stop(', 'static void tp_iichid_input_reset_and_publish(tp_iichid_t *);\nstatic void tp_iichid_poll_stop(')
sub('s->ti_input.ic_pointer.buttons=0;tp_iichid_publish_events(s,NULL,0);','tp_iichid_input_reset_and_publish(s);')
sub('static int\n tp_iichid_stream_wput(',''.join(actual(name) for name in
    ('tap_end','tap_begin','tap_tick','tap_notify','input_reset_and_publish','tap_frame'))+'static int\n tp_iichid_stream_wput(')
sub('tp_iichid_tap_end(tp_iichid_t *sc, int reason)\n{','tp_iichid_tap_end(tp_iichid_t *sc, int reason)\n{\n        (void)reason;')
print(code)
print(Path('tests/wheel.c').read_text())
if mode=='streams':
    print('int main(void){regression();testwheel();(void)tp_iichid_tap_tick;(void)tp_iichid_tap_frame;}')
    sys.exit(0)
assert mode=='xorg'
def pinned(name,digest):
    b=(source/name).read_bytes()
    assert hashlib.sha256(b).hexdigest()==digest
    return b.decode()
v=pinned('sun_mouse.c','52af149d45480f74c252700df68be22708dcdde381227d856b21b2f04dfcc4dc')
m=pinned('mouse.c','45d5d854bd754eb34b9d02ce09d87c3434cd0b06da66da2712dbad8374b4275a')

def extract(s,l,r):
    a=s.index(l)
    return s[a:s.index(r,a)]
c=r"""
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <sys/types.h>
#include "tp_iichid_input.h"
#include "tp_vuid_map.h"
#define FALSE 0
#define TRUE 1
#define xf86Msg(...) abort()
#define LogMessageVerbSigSafe(...) abort()
#define xf86RemoveEnabledDevice(...) abort()
#define TimerSet(...) 0
#define vuidFlushAbsEvents(...) abort()
#define miPointerGetScreen(...) NULL
#define XF86SCRNINFO(x) ((void)(x),(ScrnInfoPtr)NULL)
#define MSE_MAXBUTTONS 24
#define PROT_MMHIT 999
typedef void *ScreenPtr;
typedef int Bool;
typedef struct {int HDisplay,VDisplay;} screen;
typedef struct {screen *currentMode;} *ScrnInfoPtr;
typedef struct {int fd;void *private;} *InputInfoPtr;
typedef struct { int negativeZ,positiveZ,lastButtons,protocolID,buttonMap[MSE_MAXBUTTONS];void (*PostEvent)(InputInfoPtr,int,int,int,int,int); } Mouse,*MouseDevPtr;
typedef struct {unsigned char *buffer;Firm_event event;int relToAbs,absX,absY,remove_timer;} Vuid,*VuidMsePtr;
static Vuid vm;
#define getVuidMsePriv(...) (&vm)
#define HAVE_VUID_WHEEL
#define SYSCALL(x) do { x; } while(0)
#define MSE_NOZMAP -1
#define MSE_MAPTOX -2
#define MSE_MAPTOY -3
static int wheelkey,amount;
static int head,outx,outy,keys;
static ssize_t read(int fd,void *buf,size_t sz) {
    assert(fd==99&&sz==16);
    if(head==tail){
        mblk_t *m=allocb(sizeof(ssize_t),0);assert(m);m->type=M_READ;
        tp_iichid_stream_wput(pair+1,m);assert(!answer);
        errno=EAGAIN;return -1;
    }
    memcpy(buf,queue+head++,sz);return sz;
}
""" +extract(v,'static int\nvuidMouseWheelInit(InputInfoPtr pInfo)\n{','\n}')+'\n}\n'+extract(v,'static void\nvuidReadInput(InputInfoPtr pInfo)\n{','\n}')+'\n}\n'
c+=extract(m,'static char reverseMap[16]','\n#define reverseBits')+'\n'+next(l for l in m.splitlines() if l.startswith('#define reverseBits'))+'\n'
c+=r"""
static void sink(InputInfoPtr pInfo,int truebuttons,int dx,int dy,int dz,int w) {
    MouseDevPtr pMse=pInfo->private;int b,i,buttons=0,zbutton=0,zbuttoncount=0;
""" +extract(m,'    if (pMse->protocolID == PROT_MMHIT)\n        b = reverseBits','    /* Map the Z axis')+r"""

""" +extract(m,'    /* Map the Z axis movement. */','    switch (pMse->negativeW)')+r"""
    assert(!dz&&!w);
    outx=dx;outy=dy;keys=buttons;pMse->lastButtons=truebuttons;
    wheelkey=zbutton;amount=zbuttoncount;
}
"""
print(c)
print('#define HOST_SINK\n#define pair contact_pair')
print(Path('tests/gestures.c').read_text())
print('#undef pair')
print(Path('tests/xorg.c').read_text().replace('/* PULSE_TEST */',Path('tests/pulse.c').read_text()))
