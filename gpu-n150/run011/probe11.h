/* Included only by the synthetic X03 client in the disposable RUN011 VM. */
#include <xcb/xcb.h>
#include <xcb/present.h>

static void checked11(xcb_connection_t *c, xcb_void_cookie_t cookie) {
    xcb_generic_error_t *e=xcb_request_check(c,cookie);
    if (e) fprintf(stderr,"XCB error=%u major=%u minor=%u\n", e->error_code,e->major_code,e->minor_code);
    REQUIRE(!e);
}

/* Use a second authenticated connection. The real server may send Idle first. */
static void present11(Window root) {
    Window test=XCreateSimpleWindow(d,root,100,100,40,40,0,0,0);
    XSelectInput(d,test,StructureNotifyMask|ExposureMask|ButtonPressMask|ButtonReleaseMask);
    XMapWindow(d,test);
    XSetInputFocus(d,test,RevertToParent,CurrentTime);
    XResizeWindow(d,test,64,48);
    XSync(d,False);
    Window focus,rt,child;
    int revert,x,y,rx,ry;
    unsigned int mask;
    XEvent xe;
    XGetInputFocus(d,&focus,&revert);
    REQUIRE(focus==test);
    REQUIRE(XCheckTypedWindowEvent(d,test,ConfigureNotify,&xe));
    REQUIRE(xe.xconfigure.width==64 && xe.xconfigure.height==48);
    while (XCheckTypedWindowEvent(d,test,Expose,&xe)) {}
    XClearArea(d,test,0,0,64,48,True);
    REQUIRE(XTestFakeMotionEvent(d,0,109,113,CurrentTime));
    REQUIRE(XTestFakeButtonEvent(d,1,True,CurrentTime));
    REQUIRE(XTestFakeButtonEvent(d,1,False,CurrentTime));
    XSync(d,False);
    REQUIRE(XCheckTypedWindowEvent(d,test,Expose,&xe));
    REQUIRE(XCheckTypedWindowEvent(d,test,ButtonPress,&xe) && xe.xbutton.button==1);
    REQUIRE(XCheckTypedWindowEvent(d,test,ButtonRelease,&xe) && xe.xbutton.button==1);
    REQUIRE(XQueryPointer(d,test,&rt,&child,&rx,&ry,&x,&y,&mask));
    REQUIRE(x==9 && y==13 && !(mask&Button1Mask));
    puts("FOCUS RESIZE EXPOSE XTEST-POINTER PASS");

    xcb_connection_t *c=xcb_connect(NULL,NULL);
    REQUIRE(c && !xcb_connection_has_error(c));
    xcb_present_query_version_reply_t *ver=xcb_present_query_version_reply(c,
        xcb_present_query_version(c,1,0),NULL);
    REQUIRE(ver && ver->major_version>=1);
    printf("PRESENT version=%u.%u\n",ver->major_version,ver->minor_version);
    free(ver);
    uint32_t eid=xcb_generate_id(c);
    checked11(c,xcb_present_select_input_checked(c,eid,test,
        XCB_PRESENT_EVENT_MASK_COMPLETE_NOTIFY|XCB_PRESENT_EVENT_MASK_IDLE_NOTIFY));
    xcb_pixmap_t pix[2];
    xcb_gcontext_t gc=xcb_generate_id(c);
    checked11(c,xcb_create_gc_checked(c,gc,test,0,NULL));
    for (int i=0;i<2;++i) {
        pix[i]=xcb_generate_id(c);
        checked11(c,xcb_create_pixmap_checked(c,DefaultDepth(d,0),pix[i],test,64,48));
    }
    for (unsigned int n=1;n<=8;++n) {
        uint32_t p=pix[n%2], color=n*0x010509;
        xcb_rectangle_t box={0,0,64,48};
        checked11(c,xcb_change_gc_checked(c,gc,XCB_GC_FOREGROUND,&color));
        checked11(c,xcb_poly_fill_rectangle_checked(c,p,gc,1,&box));
        printf("SUBMIT %u %u\n",n,p);
        checked11(c,xcb_present_pixmap_checked(c,test,p,n,0,0,0,0,0,0,0,
            XCB_PRESENT_OPTION_COPY,0,0,0,0,NULL));
        int done=0,idle=0;
        while (!done || !idle) {
            xcb_generic_event_t *ev=xcb_wait_for_event(c);
            REQUIRE(ev && (ev->response_type&127)==XCB_GE_GENERIC);
            xcb_present_complete_notify_event_t *co=(void *)ev;
            REQUIRE(co->event==eid && co->window==test && co->serial==n);
            if (co->event_type==XCB_PRESENT_COMPLETE_NOTIFY) {
                REQUIRE(!done && co->kind==XCB_PRESENT_COMPLETE_KIND_PIXMAP &&
                        co->mode==XCB_PRESENT_COMPLETE_MODE_COPY);
                printf("COMPLETE %u %u %llu %llu\n",n,p,
                    (unsigned long long)co->ust,(unsigned long long)co->msc);
                done=1;
            } else {
                xcb_present_idle_notify_event_t *id=(void *)ev;
                REQUIRE(!idle && id->event_type==XCB_PRESENT_IDLE_NOTIFY && id->pixmap==p);
                printf("IDLE %u %u\n",n,p);
                idle=1;
            }
            free(ev);
        }
        XImage *frame=XGetImage(d,test,31,23,1,1,AllPlanes,ZPixmap);
        REQUIRE(frame && (XGetPixel(frame,0,0)&0xffffffUL)==color);
        XDestroyImage(frame);
        printf("RELEASE %u %u %06x\n",n,p,color);
    }
    for (int i=0;i<2;++i) checked11(c,xcb_free_pixmap_checked(c,pix[i]));
    checked11(c,xcb_free_gc_checked(c,gc));
    xcb_disconnect(c);
    XDestroyWindow(d,test);
    XSync(d,False);
}

static void pixels11(GLboolean dbl) {
    const unsigned int palette[]={0xff0000,0x00ff00,0x0000ff,0xffff00,0x00ffff};
    const int xy[][2]={{0,0},{31,0},{0,31},{31,31},{16,16}};
    for (int n=0;n<2;++n) {
        unsigned int rgb[5];
        glEnable(GL_SCISSOR_TEST);
        for (int i=0;i<5;++i) {
            unsigned int c=palette[(i+n)%5];
            int x=xy[i][0],y=31-xy[i][1];
            glScissor(x,y,1,1);
            glClearColor(!!(c&0xff0000),!!(c&0xff00),!!(c&0xff),1);
            glClear(GL_COLOR_BUFFER_BIT);
            unsigned char pixel[4]={0};
            glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            rgb[i]=(pixel[0]<<16)|(pixel[1]<<8)|pixel[2];
            REQUIRE(glGetError()==GL_NO_ERROR && rgb[i]==c);
        }
        glDisable(GL_SCISSOR_TEST);
        glFinish();
        if (dbl) glXSwapBuffers(d,w);
        glXWaitGL();
        XSync(d,False);
        XImage *img=XGetImage(d,w,0,0,32,32,AllPlanes,ZPixmap);
        REQUIRE(img && img->red_mask==0xff0000 && img->green_mask==0xff00 && img->blue_mask==0xff);
        for (int i=0;i<5;++i) {
            unsigned int value=XGetPixel(img,xy[i][0],xy[i][1])&0xffffff;
            printf("PIXEL %d %d %d %d %06x %06x\n",n,xy[i][0],xy[i][1],31-xy[i][1],rgb[i],value);
            REQUIRE(value==rgb[i]);
        }
        XDestroyImage(img);
    }
}
