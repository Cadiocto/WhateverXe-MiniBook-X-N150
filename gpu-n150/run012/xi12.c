/* VM client. Verify both raw XI2 source identity and delivered core events. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/vuid_event.h>
#include <X11/Xlib.h>
#include <X11/extensions/XInput2.h>
#define CHECK(c) do { if(!(c)){fprintf(stderr,"failed %d %s\n",__LINE__,#c); exit(1);} } while(0)
static Display *d;
static Window root;
static int opcode,pad,usb,padid,usbid;
static int locate(const char *name,int enabled) {
    int count,n=0,id=0;
    XIDeviceInfo *list=XIQueryDevice(d,XIAllDevices,&count);
    CHECK(list);
    for(int i=0;i<count;i++) if (!strcmp(list[i].name,name)) {
        if (!!list[i].enabled==enabled) id=list[i].deviceid;
        n++;
    }
    XIFreeDeviceInfo(list);
    CHECK(n<=1);
    return id;
}
static Firm_event event(int id,int value) {
    Firm_event e={0};
    e.id=id; e.value=value;
    return e;
}
static void send12(int fd,Firm_event *e,int n) {
    size_t bytes=n*sizeof(*e);
    CHECK(write(fd,e,bytes)==(ssize_t)bytes);
}
static unsigned pos(int *x,int *y) {
    Window rt,child; int a,b; unsigned mask;
    CHECK(XQueryPointer(d,root,&rt,&child,x,y,&a,&b,&mask));
    return mask;
}
static void expect(int id,const int *pattern,int n) {
    int raw=0,core=0;
    for(int k=0;k<200;k++) {
        while(XPending(d)) {
            XEvent e; XNextEvent(d,&e);
            if (e.type==GenericEvent && e.xcookie.extension==opcode &&
                XGetEventData(d,&e.xcookie)) {
                XIRawEvent *a=e.xcookie.data;
                if ((a->evtype==XI_RawButtonPress||a->evtype==XI_RawButtonRelease) &&
                    a->sourceid==id && a->deviceid==id) {
                    int val=(a->evtype==XI_RawButtonPress?1:-1)*a->detail;
                    printf("XI2 %d %d\n",a->sourceid,val);
                    CHECK(raw<n && pattern[raw++]==val);
                }
                XFreeEventData(d,&e.xcookie);
            }
            if (e.type==ButtonPress || e.type==ButtonRelease) {
                int val=(e.type==ButtonPress?1:-1)*(int)e.xbutton.button;
                printf("CORE %d\n",val);
                CHECK(!e.xbutton.send_event && core<n && pattern[core++]==val);
            }
        }
        if(raw==n && core==n)return;
        usleep(5000);
    }
    fprintf(stderr,"events id=%d raw=%d core=%d wanted=%d\n",id,raw,core,n);
    exit(2);
}
static void single(int fd,int b,int state) {
    Firm_event e=event(BUT_FIRST+b-1,state);
    int val=state?b:-b;
    send12(fd,&e,1);
    expect(fd==pad?padid:usbid,&val,1);
}
static void move12(int dx,int dy,int want) {
    int x0,y0,x,y;
    pos(&x0,&y0);
    Firm_event e[2]={event(LOC_X_DELTA,dx),event(LOC_Y_DELTA,-dy)};
    send12(pad,e,2);
    for(int i=0;i<200;i++){
        unsigned m=pos(&x,&y);
        CHECK(!!(m&Button1Mask)==want);
        if ((dx>0?x>x0:x<x0) && (dy>0?y>y0:y<y0) &&
            (abs(dx)<1000 || (x==(dx>0?DisplayWidth(d,0)-1:0) && y==(dy>0?DisplayHeight(d,0)-1:0)))) {
            printf("POINTER %d %d held=%d\n",x,y,want); return;
        }
        usleep(5000);
    }
    CHECK(0);
}
int main(void) {
    int a,b,major=2,minor=2;
    setbuf(stdout,NULL);
    d=XOpenDisplay(NULL); CHECK(d);
    root=DefaultRootWindow(d);
    CHECK(XQueryExtension(d,"XInputExtension",&opcode,&a,&b));
    CHECK(XIQueryVersion(d,&major,&minor)==Success);
    padid=locate("FixturePad",1); usbid=locate("FixtureUSB",1);
    printf("XI %d.%d pad=%d usb=%d\n",major,minor,padid,usbid);
    CHECK(padid && usbid && padid!=usbid);
    unsigned char bits[XIMaskLen(XI_LASTEVENT)]={0};
    XIEventMask mask={XIAllDevices,sizeof(bits),bits};
    XISetMask(bits,XI_RawButtonPress); XISetMask(bits,XI_RawButtonRelease);
    CHECK(XISelectEvents(d,root,&mask,1)==Success);
    XSelectInput(d,root,ButtonPressMask|ButtonReleaseMask|PointerMotionMask);
    XSync(d,False);
    pad=open("pad",O_WRONLY|O_NONBLOCK); usb=open("usb",O_WRONLY|O_NONBLOCK);
    CHECK(pad>=0 && usb>=0);
    move12(-3000,-3000,0); move12(3000,3000,0);
    XWarpPointer(d,None,root,0,0,0,0,250,250); XSync(d,False);
    Firm_event burst[]={event(BUT_FIRST,1),event(BUT_FIRST,0),event(BUT_FIRST,1),event(BUT_FIRST,0),
                        event(BUT_FIRST+2,1),event(BUT_FIRST+2,0)};
    const int clicks[]={1,-1,1,-1,3,-3};
    send12(pad,burst,6); expect(padid,clicks,6);
    single(pad,1,1);
    move12(10,9,1);
    single(usb,3,1); single(usb,3,0);
    move12(-10,-9,1); single(pad,1,0);
    for(int s=-1;s<=1;s+=2) {
        Firm_event e=event(WHEEL_DEVID<<8,s);
        int z=s>0?4:5, pattern[]={z,-z};
        send12(pad,&e,1); expect(padid,pattern,2);
    }
    Firm_event end=event(0,1234567);
    send12(usb,&end,1);
    for(int i=0;i<100 && locate("FixtureUSB",1);i++)usleep(10000);
    CHECK(!locate("FixtureUSB",1) && locate("FixturePad",1)==padid);
    single(pad,3,1); single(pad,3,0);
    printf("VUID XI2 double right drag wheel peer ENODEV PASS\n");
    close(pad); close(usb); XCloseDisplay(d);
    return 0;
}
