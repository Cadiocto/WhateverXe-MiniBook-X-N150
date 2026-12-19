"""Private D-Bus session controller copied into a disposable VM test profile."""
import json,os,subprocess as sp,sys,time


def names():
    args=['dbus-send','--session','--print-reply','--dest=org.freedesktop.DBus',
          '/org/freedesktop/DBus','org.freedesktop.DBus.ListNames']
    proc=sp.run(args,text=True,capture_output=True,timeout=5)
    proc.check_returncode()
    return sorted(l.strip().split('"')[1] for l in proc.stdout.splitlines()
                  if 'string "' in l and not l.strip().startswith('string ":'))


def owner(name):
    result=sp.run(['dbus-send','--session','--print-reply','--dest=org.freedesktop.DBus',
        '/org/freedesktop/DBus','org.freedesktop.DBus.GetNameOwner','string:'+name],
        text=True,capture_output=True,timeout=4)
    for line in result.stdout.splitlines():
        if line.strip().startswith('string ":'):return line.split('"')[1]
    return None


def start():
    if (os.getuid()==0 or os.getenv('DISPLAY')!=':910' or not os.getenv('DBUS_SESSION_BUS_ADDRESS')
            or not os.environ.get('HOME','').startswith('/var/tmp/oi-gpu.native/components/desk-')):
        return 2
    print('PRIVATE UID',os.getuid(),flush=True)
    env=dict(os.environ)
    session=sp.Popen(['mate-session','--failsafe','--debug'],env=env)
    caja=None
    try:
        # The session starts the registered required components, including its
        # own Marco and panel. Never invoke --replace against that session.
        for _ in range(12):
            time.sleep(1)
            live=names()
            if session.poll() is not None or ('org.mate.Panel' in live and
                    'org.gnome.SessionManager' in live):break
        print('required components',live,flush=True)
        initial=owner('org.mate.Panel')
        time.sleep(3)
        if 'org.mate.Caja' not in names():
            caja=sp.Popen(['caja','--no-default-window','--force-desktop'],env=env)
        time.sleep(4)
        live=names()
        print('BUS',json.dumps(live),flush=True)
        print('GROUP',sp.check_output(['/usr/bin/ps','-e','-o','pid,pgid,comm'],
              text=True).splitlines()[0],flush=True)
        for l in sp.check_output(['/usr/bin/ps','-e','-o','pid,pgid,comm'],text=True).splitlines():
            if len(l.split())>=3 and l.split()[1]==str(os.getpgrp()):print(l,flush=True)
        # Import bindings without the wireless client or access to a service.
        for interpreter in ['/usr/bin/python3','/usr/bin/python3.14']:
            if os.path.isfile(interpreter):
                sp.run([interpreter,'-I','-B','-c',
                     'import sys,importlib.util; print("PYTHON",sys.version.split()[0],importlib.util.find_spec("gi"))'],
                     timeout=8)
        bindings=sp.run(['/usr/bin/python3','-I','-B','-c',
            'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango, Gio; print("GI GTK",Gtk.get_major_version(),Gtk.get_minor_version())'],timeout=12)
        print('BINDINGS',bindings.returncode,flush=True)
        probe=os.path.join(os.path.dirname(__file__),'gtk_mock11.py')
        private=sp.run(['/usr/bin/python3','-I','-B',probe],timeout=12)
        print('PRIVATE BINDINGS',private.returncode,flush=True)
        window=sp.run(['window11'],timeout=12)
        tray=sp.run(['tray11'],timeout=10)
        print('PANEL',json.dumps([initial,owner('org.mate.Panel')]),flush=True)
        if caja is not None and caja.poll() is None:
            # Release the session registration while the manager can still reply.
            quit_app=sp.run(['caja','--quit'],timeout=8)
            try:caja.wait(timeout=6)
            except sp.TimeoutExpired:pass
            print('CAJA quit=%s exited=%s removed=%s'%(quit_app.returncode,caja.poll(),
                  'org.mate.Caja' not in names()),flush=True)
        before=session.poll()
        logout=sp.run(['mate-session-save','--force-logout'],timeout=8)
        code=session.wait(timeout=12)
        if caja is not None:caja.wait(timeout=7)
        time.sleep(2)
        after=names()
        print('EXIT',json.dumps(dict(session=code,caja=caja.poll() if caja else 'managed',
             logout=logout.returncode,before=before,window=window.returncode,
             tray=tray.returncode,services=after)),flush=True)
        return int(not (before is None and code==logout.returncode==0 and
               (caja is None or caja.returncode==0) and window.returncode==tray.returncode==0))
    finally:
        for app in [caja,session]:
            if app and app.poll() is None:
                app.terminate()
                try:app.wait(timeout=2)
                except sp.TimeoutExpired:app.kill();app.wait()


if __name__=='__main__':sys.exit(start())
