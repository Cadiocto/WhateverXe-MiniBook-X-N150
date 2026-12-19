/* X11/EWMH client in the single virtual screen. Never open an owner's display. */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/extensions/XTest.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int errors;
static int record(Display *d,XErrorEvent *e) {
    fprintf(stderr,"XError %d request %d\n",e->error_code,e->request_code);
    ++errors;
    return 0;
}
static Window selection(Display *d,const char *s) {
    return XGetSelectionOwner(d,XInternAtom(d,s,False));
}
static int listed(Display *d,Window root,Window w) {
    Atom type;
    int bits,ok=0;
    unsigned long count,left;
    unsigned char *data=NULL;
    if (XGetWindowProperty(d,root,XInternAtom(d,"_NET_CLIENT_LIST",False),0,4096,
            False,XA_WINDOW,&type,&bits,&count,&left,&data)==Success && type==XA_WINDOW &&
            bits==32 && !left && data) {
        for (unsigned long i=0;i<count;++i) if (((Window *)data)[i]==w) ok=1;
    }
    if (data) XFree(data);
    return ok;
}
int main(void) {
    if (!getuid() || !getenv("DISPLAY") || strcmp(getenv("DISPLAY"),":910")) return 2;
    Display *d=XOpenDisplay(NULL);
    if (!d) return 3;
    XSetErrorHandler(record);
    Window root=DefaultRootWindow(d);
    Window wm=selection(d,"WM_S0"),tray=selection(d,"_NET_SYSTEM_TRAY_S0");
    Window w=XCreateSimpleWindow(d,root,120,160,160,100,0,0,0x334455);
    XStoreName(d,w,"Offline window control");
    XSelectInput(d,w,StructureNotifyMask|ExposureMask|FocusChangeMask|ButtonPressMask|ButtonReleaseMask);
    XMapRaised(d,w);
    XSync(d,False);
    int managed=0;
    for (int i=0;i<30 && !managed;i++) {
        usleep(100000);
        managed=listed(d,root,w);
    }
    XResizeWindow(d,w,250,138);
    XWindowAttributes a;
    for (int i=0;i<20;i++) {
        usleep(50000);
        if (XGetWindowAttributes(d,w,&a) && a.width==250 && a.height==138) break;
    }
    int x,y,rev;
    Window child,focus;
    if (!XTranslateCoordinates(d,w,root,45,43,&x,&y,&child)) return 4;
    XTestFakeMotionEvent(d,0,x,y,CurrentTime);
    XTestFakeButtonEvent(d,1,True,CurrentTime);
    XTestFakeButtonEvent(d,1,False,CurrentTime);
    XClearArea(d,w,0,0,0,0,True);
    XSync(d,False);
    usleep(300000);
    XGetInputFocus(d,&focus,&rev);
    XEvent event;
    int expose=XCheckTypedWindowEvent(d,w,Expose,&event);
    int sized=a.width==250 && a.height==138;
    printf("EWMH wm=%d managed=%d focus=%d resized=%d exposed=%d tray=%d errors=%d\n",
           !!wm,managed,focus==w,sized,!!expose,!!tray,errors);
    XDestroyWindow(d,w);
    XSync(d,False);
    XCloseDisplay(d);
    return !(wm && managed && focus==w && sized && expose && !errors);
}
