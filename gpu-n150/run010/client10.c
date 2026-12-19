/* A synthetic client restricted to the private VM display. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/XKBlib.h>
#include <X11/Xatom.h>
#include <X11/keysym.h>
#include <X11/extensions/XTest.h>
#include <GL/glx.h>
#include <GL/gl.h>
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

static void input(Window root) {
    int opcode, event, error, major=XkbMajorVersion, minor=XkbMinorVersion;
    REQUIRE(XkbQueryExtension(d,&opcode,&event,&error,&major,&minor));
    printf("XKB version=%d.%d\n",major,minor);
    /* Query the live device. GetKbdByName can invoke xkbcomp on a
       different, reconstructed description, even if load is false. */
    XkbDescPtr k = XkbGetMap(d, XkbAllMapComponentsMask, XkbUseCoreKbd);
    REQUIRE(k && k->map && k->min_key_code<=38 && k->max_key_code>=38);
    REQUIRE(XkbGetNames(d, XkbKeyNamesMask, k)==Success);
    REQUIRE(k->names && k->names->keys);
    REQUIRE(XkbGetCompatMap(d, XkbAllCompatMask, k)==Success);
    REQUIRE(k->compat && k->compat->num_si>0);
    puts("XKB live map names compat PASS");
    REQUIRE(!memcmp(k->names->keys[38].name, "AC01", 4));
    REQUIRE(XkbKeyNumGroups(k,38)==2 && XkbKeySymEntry(k,38,0,0)==XK_a);
    REQUIRE(XkbKeySymEntry(k,38,1,1)==XK_Cyrillic_EF);
    printf("XKB AC01 groups=2 types=%u interpretations=%u\n",
           (unsigned)k->map->num_types, (unsigned)k->compat->num_si);
    XkbFreeKeyboard(k,XkbAllComponentsMask,True);
    Atom type;
    int format;
    unsigned long n,left;
    unsigned char *s = NULL;
    const char expected[]="evdev\0pc105\0us,ru\0\0grp:alt_shift_toggle";
    REQUIRE(XGetWindowProperty(d,root,XInternAtom(d,"_XKB_RULES_NAMES",False),0,100,False,
             XA_STRING,&type,&format,&n,&left,&s)==Success);
    printf("RULES bytes=%lu remaining=%lu format=%d\n",n,left,format);
    if (s && type==XA_STRING && format==8) {
        fputs("RMLVO ",stdout);
        for (unsigned long j=0;j<n;j++)
            putchar(s[j] ? s[j] : '|');
        putchar('\n');
    }
    REQUIRE(s && type==XA_STRING && format==8 && !left && n==sizeof(expected)
           && !memcmp(s,expected,sizeof(expected)));
    XFree(s);
    puts("RULES evdev pc105 us,ru grp:alt_shift_toggle");
    w=XCreateSimpleWindow(d,root,0,0,100,100,0,0,0);
    XSelectInput(d,w,KeyPressMask);
    XMapWindow(d,w);
    XSetInputFocus(d,w,RevertToParent,CurrentTime);
    XSync(d,False);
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
    XDestroyWindow(d,w);
    puts("INPUT shift caps groups PASS");
}

static void render(Window root) {
    int major=0,minor=0;
    REQUIRE(glXQueryVersion(d,&major,&minor));
    printf("GLX version=%d.%d server=%s vendor=%s\n",major,minor,
        glXQueryServerString(d,0,GLX_VERSION),glXQueryServerString(d,0,GLX_VENDOR));
    REQUIRE(major==1 && minor>=3);
    int attributes[]={GLX_RGBA,GLX_RED_SIZE,8,GLX_GREEN_SIZE,8,GLX_BLUE_SIZE,8,None};
    XVisualInfo *v=glXChooseVisual(d,0,attributes);
    REQUIRE(v);
    XSetWindowAttributes a;
    a.colormap=XCreateColormap(d,root,v->visual,AllocNone);
    a.border_pixel=0;
    w=XCreateWindow(d,root,0,0,32,32,0,v->depth,InputOutput,v->visual,CWColormap|CWBorderPixel,&a);
    XMapWindow(d,w); XSync(d,False);
    GLXContext ctx=glXCreateContext(d,v,NULL,True);
    REQUIRE(ctx && glXMakeCurrent(d,w,ctx));
    const GLubyte *r=glGetString(GL_RENDERER);
    REQUIRE(r && glGetString(GL_VERSION));
    printf("RENDERER=%s version=%s direct=%d\n",r,glGetString(GL_VERSION),glXIsDirect(d,ctx));
    REQUIRE(strstr((const char *)r,"softpipe"));
    unsigned char pixel[4]={0};
    glClearColor(1,0,1,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glFinish();
    glReadPixels(2,2,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
    REQUIRE(glGetError()==GL_NO_ERROR && pixel[0]==255 && pixel[1]==0 && pixel[2]==255);
    GLboolean dbl=GL_FALSE;
    glGetBooleanv(GL_DOUBLEBUFFER,&dbl);
    if (dbl) glXSwapBuffers(d,w);
    glXWaitGL();
    XSync(d,False);
    XImage *frame=XGetImage(d,w,2,2,1,1,AllPlanes,ZPixmap);
    REQUIRE(frame && frame->red_mask && frame->blue_mask && frame->green_mask);
    unsigned long color=XGetPixel(frame,0,0);
    REQUIRE((color & frame->red_mask)==frame->red_mask && !(color & frame->green_mask)
           && (color & frame->blue_mask)==frame->blue_mask);
    XDestroyImage(frame);
    REQUIRE(glXIsDirect(d,ctx));
    puts("XGetImage magenta PASS");
    puts("RGB 255 0 255 PASS");
    /* Wait for the parent to record pldd while the GLX context is current. */
    REQUIRE(getchar()=='q');
    REQUIRE(glXMakeCurrent(d,None,NULL));
    glXDestroyContext(d,ctx);
    XDestroyWindow(d,w); XFreeColormap(d,a.colormap); XFree(v);
}

int main(int argc, char **argv) {
    int op,ev,err;
    int diagnostic=argc==2 && !strcmp(argv[1],"--glx-diagnostic");
    REQUIRE(argc==1 || diagnostic);
    const char *display=getenv("DISPLAY");
    setbuf(stdout,NULL);
    REQUIRE(getuid()!=0 && getuid()==geteuid() && display && !strcmp(display,":910"));
    REQUIRE(getenv("XAUTHORITY") && !strcmp(getenv("XAUTHORITY"),
            "/var/tmp/oi-gpu.native/components/relocated9/home/.Xauthority"));
    alarm(45);
    d=XOpenDisplay(display);
    REQUIRE(d);
    printf("SERVER %d uid=%lu\n",VendorRelease(d),(unsigned long)getuid());
    REQUIRE(VendorRelease(d)==12101025);
    const char *extensions[]={"XKEYBOARD","XTEST","GLX","Present","DRI3","Composite","RANDR",NULL};
    for (int i=0;extensions[i];i++) {
        int ok=XQueryExtension(d,extensions[i],&op,&ev,&err);
        printf("EXT %s %d\n",extensions[i],ok);
        if (i!=4) REQUIRE(ok);
    }
    Window root=DefaultRootWindow(d);
    if (diagnostic) puts("DIAGNOSTIC ONLY after failed input");
    else input(root);
    render(root);
    XSync(d,False);
    XCloseDisplay(d);
    puts("CLOSE PASS");
    return 0;
}
