"""X11-only test host, actual Gtk.StatusIcon embedded in Gtk.Socket on an isolated X server."""
import ctypes as C,time
from fixtures import Path,Sim,sys,tempfile,state,A,telemetry
import tray,subprocess
from gi.repository import Gtk,Gdk,GLib
if sys.argv[1]=='--host':
    bar=Gtk.Window()
    bar.set_decorated(False)
    bar.move(610,0)
    socket=Gtk.Socket()
    socket.set_size_request(28,28)
    bar.add(socket)
    socket.connect('plug-removed',lambda *_:True)
    bar.show_all()
    socket.add_id(int(sys.argv[2]))
    def update(*_):
        if not os.read(0,1):
            bar.destroy()
            Gtk.main_quit()
            return False
        bar.move(620,Gdk.get_default_root_window().get_height()-28)
        return True
    import os
    GLib.io_add_watch(0,GLib.PRIORITY_DEFAULT,GLib.IO_IN|GLib.IO_HUP,update)
    Gtk.main()
    sys.exit(0)
out=Path(sys.argv[1])
def spin(t=.15):
    until=time.monotonic()+t
    while time.monotonic()<until:
        while Gtk.events_pending():Gtk.main_iteration()
        time.sleep(.003)
x=C.CDLL('libX11.so.6')
t=C.CDLL('libXtst.so.6')
x.XOpenDisplay.restype=C.c_void_p
display=C.c_void_p(x.XOpenDisplay(None))
assert display
x.XDefaultRootWindow.restype=x.XCreateSimpleWindow.restype=x.XInternAtom.restype=C.c_ulong
win=x.XCreateSimpleWindow(display,x.XDefaultRootWindow(display),0,0,1,1,0,0,0)
sel=x.XInternAtom(display,b'_NET_SYSTEM_TRAY_S0',0)
code=x.XInternAtom(display,b'_NET_SYSTEM_TRAY_OPCODE',0)
x.XSetSelectionOwner(display,sel,win,0)
x.XSync(display,0)
assert x.XGetSelectionOwner(display,sel)==win
class Msg(C.Structure):
    _fields_=[('type',C.c_int),('serial',C.c_ulong),('send',C.c_int),('display',C.c_void_p),
              ('window',C.c_ulong),('atom',C.c_ulong),('fmt',C.c_int),('data',C.c_long*5),('padding',C.c_long*24)]
def motion(xpos,ypos):
    assert t.XTestFakeMotionEvent(display,0,xpos,ypos,0)
    x.XFlush(display)
def click():
    for down in (1,0):assert t.XTestFakeButtonEvent(display,1,down,0)
    x.XFlush(display)
    spin(.4)
with tempfile.TemporaryDirectory() as d:
    h=Path(d)
    sim=Sim(h)
    sim.s=state(A,True)
    j=telemetry.Journal(h/'jour',boot=('a'*12,1))
    u=tray.Tray(h,j)
    c=u.ctrl;c.call=sim.call;c.clock=lambda:sim.t;c.smf_due=1e12;c.prefs['notify']=False
    c.work(0,'poll',())
    ev=Msg()
    for _ in range(60):
        spin(.02)
        if x.XCheckTypedWindowEvent(display,win,33,C.byref(ev)) and ev.atom==code and ev.data[1]==0:
            break
    else:raise AssertionError('no dock request')
    host=subprocess.Popen([sys.executable,'-B',__file__,'--host',str(ev.data[2])],stdin=subprocess.PIPE)
    # Wait for the actual XEmbed handshake. An interpreter starting
    # under parallel sanitizer load can outlive a fixed one-second sleep.
    launched=time.monotonic()
    while not u.icon.is_embedded() and time.monotonic()-launched<6:
        assert host.poll() is None,'XEmbed host died'
        spin(.02)
    print('XEmbed handshake ms',round(1000*(time.monotonic()-launched)),flush=True)
    spin(.15)
    assert u.icon.is_embedded()
    ok,screen,r,orient=u.icon.get_geometry()
    assert ok
    cx=r.x+r.width//2;cy=r.y+r.height//2
    motion(cx,cy)
    spin(1.7)
    assert c.pending is None and not sim.muts()
    assert any(w.get_visible() and w.get_type_hint()==Gdk.WindowTypeHint.TOOLTIP for w in Gtk.Window.list_toplevels())
    def snap(name,x0,y0,width,height):
        p=Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),x0,y0,width,height)
        assert p
        p.savev(str(out/(name+'.png')),'png',[],[])
    snap('11-hover',cx-280,0,560,184)
    click()
    assert u.views.panel.get_visible() and c.pending==('refresh',())
    px,py=u.views.panel.get_position()
    assert py>=r.y+r.height and px<=r.x<=px+390
    print('XEmbed Gtk.Socket, live tooltip, top XTEST click',r.x,r.y,px,py,flush=True)
    u.views.hide(u.views.panel)
    spin()
    host.stdin.write(b'b');host.stdin.flush()
    spin()
    ok,screen,r,orient=u.icon.get_geometry()
    assert ok and r.y>690
    motion(r.x+12,r.y+12)
    spin()
    click()
    px,py=u.views.panel.get_position()
    assert u.views.panel.get_visible() and py+u.views.panel.get_size()[1]<=r.y
    print('XEmbed bottom XTEST click',r.x,r.y,px,py,'PASS')
    u.icon.set_visible(False);c.close()
    spin()
    host.stdin.close()
    assert host.wait(timeout=4)==0
x.XCloseDisplay(display)
