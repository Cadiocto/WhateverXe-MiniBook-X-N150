// SPDX-License-Identifier: MIT
// Exercise XI2 filtering in xi12.c with a fixed in-memory event queue.
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK assert
enum { ButtonPress=4,ButtonRelease=5,GenericEvent=35,
       XI_RawButtonPress=15,XI_RawButtonRelease=16,XIAllDevices=0,opcode=132 };
typedef struct { const char *name; int enabled,deviceid; } XIDeviceInfo;
typedef struct { int evtype,sourceid,deviceid,detail; } XIRawEvent;
typedef struct { int extension; void *data; } Cookie;
typedef struct { int type; Cookie xcookie; struct {unsigned button,send_event;} xbutton; } XEvent;
static XIDeviceInfo devices[]={{"FixturePad",1,7},{"FixtureUSB",1,8}};
static XEvent queue[64];
static XIRawEvent rawq[64];
static int d=1,pending,head,acquired,released;
static XIDeviceInfo *XIQueryDevice(int display,int type,int *count) {
    assert(display==d && type==XIAllDevices);
    *count=2; return devices;
}
static void XIFreeDeviceInfo(XIDeviceInfo *list) { assert(list==devices); }
static int XPending(int display) { assert(display==d); return pending-head; }
static void XNextEvent(int display,XEvent *e) { assert(XPending(display)>0); *e=queue[head++]; }
static int XGetEventData(int display,Cookie *c) {
    assert(display==d && c->extension==opcode && c->data);
    acquired++; return 1;
}
static void XFreeEventData(int display,Cookie *c) {
    assert(display==d && c->data);
    released++; c->data=NULL;
}
static void usleep(int delay) { (void)delay; assert(0 && "event missing"); }
#include "xi.inc"
static void feed(int id,const int *pattern,int n) {
    head=pending=0;
    for (int i=0;i<n;i++) {
        assert(pending<=60);
        int val=pattern[i];
        for (int j=0;j<3;j++) {
            // Same source on master, foreign source on slave, then actual slave.
            rawq[pending]=(XIRawEvent){val>0?XI_RawButtonPress:XI_RawButtonRelease,
                j==1?70:id,j==0?2:id,abs(val)};
            queue[pending]=(XEvent){.type=GenericEvent,.xcookie={opcode,&rawq[pending]}};
            pending++;
        }
        queue[pending++]=(XEvent){.type=val>0?ButtonPress:ButtonRelease,.xbutton={abs(val),0}};
    }
    int start=acquired;
    expect(id,pattern,n);
    assert(acquired==start+3*n && acquired==released && head==pending);
}
int main(void) {
    int a=locate("FixturePad",1), b=locate("FixtureUSB",1);
    assert(a==7 && b==8);
    feed(a,(int[]){1,-1,1,-1,3,-3,4,-4,5,-5},10);
    feed(b,(int[]){3,-3},2);
    devices[1].enabled=0;
    assert(locate("FixturePad",1)==a && !locate("FixtureUSB",1) && locate("FixtureUSB",0)==b);
    feed(a,(int[]){1,-1},2);
    printf("XI2 fixture: paired raw/core, duplicate master and wrong source filtered, USB disabled, %d cookies released PASS\n",released);
}
