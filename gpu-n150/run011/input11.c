/* Host boundary for xf86-input-mouse 1.9.5. No X server or input nodes. */
#include <assert.h>
#include <errno.h>
#include <sys/types.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define HAVE_VUID_WHEEL 1
#ifdef __sun
#include <sys/vuid_event.h>
#include <sys/vuid_wheel.h>
_Static_assert(sizeof(Firm_event)==16 && sizeof(void*)==8, "SunOS LP64 layout");
_Static_assert(LOC_X_DELTA==32640 && LOC_Y_DELTA==32641 && MS_LEFT==32544 && MS_RIGHT==32546, "codes");
#else
#define BUT_FIRST 32544
#define BUT_LAST 32553
#define VLOC_FIRST 32640
#define VLOC_LAST 32645
#define LOC_X_DELTA 32640
#define LOC_Y_DELTA 32641
#define LOC_X_ABSOLUTE 32642
#define LOC_Y_ABSOLUTE 32643
#define VUID_WHEEL 0x78
#define vuid_in_range(id,num) (((num)>>8)==(id))
#define vuid_id_offset(num) ((num)&255)
#define VUID_WHEEL_GETDELTA(n) ((signed char)((n)&255))
#define VUID_WHEEL_STATE_VERS 1
#define VUID_WHEEL_STATE_ENABLED 1
typedef struct {int vers,id;uint32_t stateflags;} wheel_state;
enum {VUIDGWHEELCOUNT=1,VUIDGWHEELSTATE,VUIDSWHEELSTATE};
typedef struct {unsigned short id;unsigned char pair_type,pair;int value;} Firm_event;
#endif
#define W (VUID_WHEEL<<8)
#define SYSCALL(call) do {call;} while (errno==EINTR && i<0)
#define xf86Msg(...) ((void)0)
#define LogMessageVerbSigSafe(...) ((void)0)
#define TimerSet(...) 0
#define FALSE 0
#define TRUE 1
typedef int Bool;
typedef struct {int HDisplay,VDisplay;} Mode;
typedef struct {Mode *currentMode;} *ScreenPtr,*ScrnInfoPtr;
#define miPointerGetScreen(x) ((ScreenPtr)0)
#define XF86SCRNINFO(s) (s)
struct device;
typedef struct device *InputInfoPtr;
typedef struct {int lastButtons;void (*PostEvent)(InputInfoPtr,int,int,int,int,int);} Mouse,*MouseDevPtr;
typedef struct {
    Firm_event event,queue[8];
    unsigned char *buffer;
    int absX,absY,relToAbs,remove_timer;
#ifdef EDGE_TRIAL
    Bool preserveButtonEdges;
#endif
    int fail,enabled,head,tail,removed,interrupt,dx,dy,z,w,edges,posts;
} Vuid,*VuidMsePtr;
struct device {int fd;Mouse *private;Vuid v;};
static struct device nodes[2];
static Mouse mice[2];
static VuidMsePtr getVuidMsePriv(InputInfoPtr p){return &p->v;}
static void xf86RemoveEnabledDevice(InputInfoPtr p){p->v.removed++;}
static void vuidFlushAbsEvents(InputInfoPtr p,int x,int y,int *a,int *b){assert(0);}
static int mock_ioctl(int fd,int cmd,void *arg){
    Vuid *v=&nodes[fd].v;
    if(v->fail==cmd){errno=EINVAL;return -1;}
    if(cmd==VUIDGWHEELCOUNT){*(int*)arg=1;return 0;}
    wheel_state *s=arg;
    assert(s->vers==1 && !s->id);
    if(cmd==VUIDGWHEELSTATE)s->stateflags=v->enabled;
    else {assert(cmd==VUIDSWHEELSTATE);v->enabled=s->stateflags;}
    return 0;
}
static ssize_t mock_read(int fd,void *buf,size_t n){
    Vuid *v=&nodes[fd].v;
    assert(n==sizeof(Firm_event));
    if(v->interrupt){errno=v->interrupt;v->interrupt=0;return -1;}
    if(v->head==v->tail){errno=EAGAIN;return -1;}
    memcpy(buf,&v->queue[v->head++],n);
    return n;
}
#define ioctl mock_ioctl
#define read mock_read
#include "sun.inc"
static void sink(InputInfoPtr p,int buttons,int dx,int dy,int dz,int dw){
    Vuid *v=&p->v;
    v->dx=dx;v->dy=dy;v->z=dz;v->w=dw;v->posts++;
    v->edges+=buttons!=p->private->lastButtons;
    p->private->lastButtons=buttons;
}
static void put(int id,int event,int delta){
    Vuid *v=&nodes[id].v;
    assert(v->tail<8);
    v->queue[v->tail++]=(Firm_event){.id=event,.value=delta};
}
static void check(int id,int b,int x,int y,int z){
    InputInfoPtr p=nodes+id;
    Vuid *v=&p->v;
    int posts=v->posts;
    vuidReadInput(p);
    assert(v->posts==posts+1 && v->head==v->tail);
    assert(p->private->lastButtons==b && v->dx==x && v->dy==y && v->z==z && !v->w);
    v->head=v->tail=0;
}
int main(void){
    for(int id=0;id<2;id++){
        InputInfoPtr p=nodes+id;
        p->fd=id;p->private=mice+id;p->private->PostEvent=sink;
        p->v.buffer=(unsigned char*)&p->v.event;
        const int failures[]={VUIDGWHEELCOUNT,VUIDGWHEELSTATE,VUIDSWHEELSTATE};
        for(int fail=0;fail<3;fail++){
            p->v.fail=failures[fail];
            assert(!vuidMouseWheelInit(p) && !p->v.enabled);
        }
        p->v.fail=0;
        assert(vuidMouseWheelInit(p) && p->v.enabled==1);
    }
    Vuid *pad=&nodes[0].v;
    /* Negative control. A single Xorg read loop merges both button edges. */
    put(0,BUT_FIRST,1);put(0,BUT_FIRST,0);check(0,0,0,0,0);
    assert(pad->edges==0);
    for(int i=0;i<4;i++){
        int n=(i==3?2:0);
        put(0,BUT_FIRST+n,1);check(0,n?1:4,0,0,0);
        put(0,BUT_FIRST+n,0);check(0,0,0,0,0);
    }
    assert(pad->edges==8);
    put(0,BUT_FIRST,1);check(0,4,0,0,0);
    pad->interrupt=EINTR;
    for(int i=0;i<800;i++){
        int d=i%2?-1:1;
        put(0,LOC_X_DELTA,5*d);put(0,LOC_Y_DELTA,-50*d);
        put(1,BUT_FIRST+2,i%2);put(1,LOC_X_DELTA,-d);
        check(1,i%2,-d,0,0);
        check(0,4,5*d,50*d,0);
    }
    nodes[1].v.interrupt=ENODEV;
    vuidReadInput(nodes+1);
    assert(nodes[1].v.removed==1 && !pad->removed);
    put(0,BUT_FIRST,0);check(0,0,0,0,0);
    put(0,W,255);check(0,0,0,0,1);
    put(0,W,3);check(0,0,0,0,-3);
    check(0,0,0,0,0);assert(pad->edges==10);
    puts("PASS mouse 1.9.5 VUID wheel-init failures=6 coalesced-edges=0 split-edges=8 drag=800 parallel=800 USB removal isolated dz=1,-3");
    return 0;
}
