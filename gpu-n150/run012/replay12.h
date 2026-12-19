/* Linked only into the VM fixture. Uses the real static VUID reader and
 * illumos Firm_event records. No tracing or entry points in the normal DDX. */
static int states12[5], count12;
static void capture12(InputInfoPtr p,int buttons,int dx,int dy,int dz,int dw)
{
    MouseDevPtr m=p->private;
    if (dx||dy||dz||dw||count12>=5) FatalError("bad edge replay");
    if (buttons!=m->lastButtons) states12[count12++]=buttons;
    m->lastButtons=buttons;
}

static void replay12(InputInfoPtr p,VuidMsePtr v)
{
    int fd[2], saved=p->fd, cases=0;
    MouseDevPtr m=p->private;
    void (*post)(InputInfoPtr,int,int,int,int,int)=m->PostEvent;
    int old=m->lastButtons;
    if (pipe(fd) || fcntl(fd[0],F_SETFL,O_NONBLOCK)<0)
        FatalError("no event pipe");
    p->fd=fd[0]; m->PostEvent=capture12;
    for (int initial=0;initial<8;initial++)
    for (int stream=0;stream<1296;stream++)
    for (int cuts=0;cuts<8;cuts++) {
        int want[4],n=0,state=initial,code=stream;
        count12=0;
        m->lastButtons=initial;
        for (int j=0;j<4;j++) {
            int op=code%6,bit=4>>(op/2);
            int next=op%2 ? state|bit : state&~bit;
            Firm_event e={0};
            e.id=BUT_FIRST+op/2; e.value=op%2;
            if (state!=next) want[n++]=next;
            code/=6; state=next;
            if (write(fd[1],&e,sizeof(e))!=sizeof(e)) FatalError("short event");
            if (j==3 || (cuts&(1<<j))) vuidReadInput(p);
        }
        if (count12!=n || state!=m->lastButtons) FatalError("edge count");
        for (int j=0;j<n;j++)
            if (states12[j]!=want[j]) FatalError("edge order");
        cases++;
    }
    close(fd[0]); close(fd[1]);
    m->PostEvent=post; m->lastButtons=old; p->fd=saved;
    xf86Msg(X_INFO,"RUN012 edges=%d ordered=%d\n",cases,(int)v->preserveButtonEdges);
}

/* Bound to the private, unprivileged display by seat12.py. Ignore device
 * discovery, serial setup and ioctls. Keep the driver's real PostEvent path. */
static int on12(InputInfoPtr p,DeviceIntPtr device)
{
    char *file=xf86SetStrOption(p->options,"Device",NULL);
    VuidMsePtr v=getVuidMsePriv(p);
    if (!v || !file || !getenv("HOME")) return BadValue;
    if (strcmp(file,"/var/tmp/oi-gpu.native/components/fifo12/pad") &&
        strcmp(file,"/var/tmp/oi-gpu.native/components/fifo12/usb")) return BadValue;
    int pad=strcmp(file,"/var/tmp/oi-gpu.native/components/fifo12/pad")==0;
    if ((int)v->preserveButtonEdges!=pad || v->relToAbs) return BadValue;
    xf86Msg(X_INFO,"RUN012 fixture=%s edges=%d\n",pad?"pad":"usb",pad);
    if (pad) replay12(p,v);
    p->fd=open(file,O_RDWR|O_NONBLOCK);
    free(file);
    if (p->fd<0) return BadValue;
    xf86AddEnabledDevice(p);
    device->public.on=TRUE;
    return Success;
}
