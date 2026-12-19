/* X11/EWMH client in the single virtual screen. Never open an owner's display. */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/extensions/XTest.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <X11/XKBlib.h>
#include <X11/keysym.h>
/* Same XTEST key sequence as client10, with focus assigned by Marco. */
#define REQUIRE(c) do { if (!(c)) { fprintf(stderr, "failed %d %s\n", __LINE__, #c); exit(1); } } while (0)
static Display *d;
static Window w;

static void key(KeySym sym, Bool down) {
    KeyCode code = XKeysymToKeycode(d, sym);
    REQUIRE(code && XTestFakeKeyEvent(d, code, down, 0));
    XSync(d, False);
}

static void letter(KeySym want) {
    XEvent ev;
    KeySym got = NoSymbol;
    int count = 0;
    key(XK_a, True);
    key(XK_a, False);
    while (XCheckWindowEvent(d, w, KeyPressMask, &ev)) {
        if (ev.xkey.keycode == 38) {
            unsigned int used;
            REQUIRE(!ev.xkey.send_event);
            REQUIRE(XkbLookupKeySym(d, ev.xkey.keycode, ev.xkey.state, &used, &got));
            count++;
            printf("KEY code=38 state=0x%x group=%u symbol=%s\n",
                   ev.xkey.state, (unsigned)XkbGroupForCoreState(ev.xkey.state), XKeysymToString(got));
        }
    }
    REQUIRE(count == 1 && got == want);
}

static void toggle(unsigned group) {
    XkbStateRec state;
    key(XK_Alt_L,True);
    key(XK_Shift_L,True);
    key(XK_Shift_L,False);
    key(XK_Alt_L,False);
    REQUIRE(XkbGetState(d,XkbUseCoreKbd,&state)==Success);
    printf("ALT_SHIFT group=%u locked=%u mods=0x%x\n",
           (unsigned)state.group,(unsigned)state.locked_group,(unsigned)state.mods);
    REQUIRE(state.group==group && state.locked_group==group && !state.mods);
}


static void keyboard(void) {
    letter(XK_a);
    key(XK_Shift_L,True); letter(XK_A); key(XK_Shift_L,False);
    key(XK_Caps_Lock,True); key(XK_Caps_Lock,False); letter(XK_A);
    key(XK_Caps_Lock,True); key(XK_Caps_Lock,False); letter(XK_a);
    REQUIRE(XkbLockGroup(d,XkbUseCoreKbd,1)); XSync(d,False); letter(XK_Cyrillic_ef);
    REQUIRE(XkbLockGroup(d,XkbUseCoreKbd,0)); XSync(d,False); letter(XK_a);
    /* Check the configured modifier chord through XTEST as well as XkbLockGroup. */
    toggle(1);
    letter(XK_Cyrillic_ef);
    key(XK_Shift_L,True); letter(XK_Cyrillic_EF); key(XK_Shift_L,False);
    toggle(0);
    letter(XK_a);
    puts("INPUT shift caps groups PASS");
}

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
    d=XOpenDisplay(NULL);
    if (!d) return 3;
    XSetErrorHandler(record);
    Window root=DefaultRootWindow(d);
    Window wm=selection(d,"WM_S0"),tray=selection(d,"_NET_SYSTEM_TRAY_S0");
    w=XCreateSimpleWindow(d,root,120,160,160,100,0,0,0x334455);
    XStoreName(d,w,"Offline window control");
    XSelectInput(d,w,KeyPressMask|StructureNotifyMask|ExposureMask|FocusChangeMask|ButtonPressMask|ButtonReleaseMask);
    XMapRaised(d,w);
    XSync(d,False);
    int managed=0;
    for (int i=0;i<30 && !managed;i++) {
        usleep(100000);
        managed=listed(d,root,w);
    }
    XResizeWindow(d,w,250,138);
    XWindowAttributes a={0};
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
    int pressed=XCheckTypedWindowEvent(d,w,ButtonPress,&event) && event.xbutton.button==1;
    int released=XCheckTypedWindowEvent(d,w,ButtonRelease,&event) && event.xbutton.button==1;
    printf("POINTER pressed=%d released=%d\n",pressed,released);
    if (focus==w && managed) keyboard();
    XDestroyWindow(d,w);
    XSync(d,False);
    XCloseDisplay(d);
    return !(wm && managed && focus==w && sized && expose && pressed && released && !errors);
}
