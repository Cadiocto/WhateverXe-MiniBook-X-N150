"""Private, short-lived, software-only MATE trial inside the VM. No owner profile."""
from pathlib import Path
import json,os,re,shutil,signal,subprocess as sp,sys,time,traceback
APPS=('mate-session','marco','mate-panel','caja')


def child():
    if (os.getuid()==0 or os.getenv('DISPLAY')!=':910' or not os.getenv('DBUS_SESSION_BUS_ADDRESS')
            or not os.getenv('HOME','').startswith('/var/tmp/oi-gpu.native/components/relocated9/home/')):
        return 2
    print('private bus started uid',os.getuid(),flush=True)
    apps={}
    def start(name,*flags):
        apps[name]=sp.Popen([name,*flags],stdin=sp.DEVNULL)
    def states(label):
        print(label,{k:v.poll() for k,v in apps.items()},flush=True)
    try:
        # A private, otherwise empty autostart directory prevents the system
        # profile, network and power applets from entering this test.
        start('mate-session','--failsafe','--debug')
        time.sleep(4)
        states('session')
        for k,args in [('marco',('--replace','--no-composite')),('mate-panel',('--replace',)),
                       ('caja',('--no-default-window','--force-desktop'))]:
            start(k,*args)
            time.sleep(2)
            states('after '+k)
        time.sleep(3)
        states('stable')
        r=sp.run(['dbus-send','--session','--print-reply','--dest=org.freedesktop.DBus',
                  '/org/freedesktop/DBus','org.freedesktop.DBus.ListNames'],capture_output=True,timeout=5)
        names=r.stdout.decode(errors='replace')
        print(names,flush=True)
        alive=all(v.poll() is None for v in apps.values())
        if shutil.which('tray11'):
            icon=sp.run(['tray11'],timeout=9)
            print('mock icon rc',icon.returncode,flush=True)
        logout=sp.run(['mate-session-save','--force-logout'],timeout=8)
        time.sleep(3)
        states('after logout')
        if alive and not r.returncode and not logout.returncode and all(v.poll()==0 for v in apps.values()):
            print('MATE clean exit',flush=True)
            return 0
        return 1
    finally:
        for proc in reversed(list(apps.values())):
            if proc.poll() is None:proc.terminate()
            try:proc.wait(timeout=3)
            except sp.TimeoutExpired:
                proc.kill()
                proc.wait()


def readiness(report):
    if set(report)!=set(APPS):raise ValueError('missing desktop programs')
    for name,row in report.items():
        if row['rc'] or any(k in row['out'].lower() for k in ('not found','not located','unresolved','fatal:')):
            raise ValueError('missing dependency '+name)


def notification(usr):
    service=usr/'share/dbus-1/services/org.mate.panel.applet.NotificationAreaAppletFactory.service'
    binary=usr/'libexec/mate/notification-area-applet'
    if not service.is_file() or not binary.is_file():return 'missing'
    source=service.read_text()
    content,count=re.subn(r'^Exec=[ \t]*/usr/libexec/mate/notification-area-applet(?=\s|$)',
                          'Exec='+str(binary),source,flags=re.M)
    if count!=1:return 'unexpected service'
    service.write_text(content)
    return 'private Exec'


def members(pgid):
    raw=sp.check_output(['/usr/bin/ps','-e','-o','pid,pgid,comm'],text=True)
    return [l for l in raw.splitlines() if len(l.split())>=2 and l.split()[1]==str(pgid)]


def run(b,index,creds,env,uid):
    import ips11
    from session10 import HOME,M
    summary={'result':'BLOCKED','uid':uid,'programs':{},'cleanup':'NOT TESTED'}
    ev=b.evidence
    name='mate11-'+str(index)
    home=HOME/name
    usr=b.base/'mate/usr'
    log=ev/(name+'.log')
    with log.open('wb') as f:
        try:
            if not uid or not home.parent.is_dir():raise ValueError('required uid')
            if index==1:
                for path in [usr.parent,*usr.parent.rglob('*')]:
                    if path.is_symlink():raise ValueError('package link')
                    path.chmod(0o755 if path.is_dir() or path.parent.name in ('bin','mate') else 0o644)
                summary['notification']=notification(usr)
                shutil.copyfile(Path(__file__),usr/'bin/control11.py')
                (usr/'bin/control11.py').chmod(0o644)
                schemas=usr/'share/glib-2.0/schemas'
                sp.run(['glib-compile-schemas',schemas],check=True,stdout=f,stderr=sp.STDOUT,timeout=35)
                (schemas/'gschemas.compiled').chmod(0o644)
                if (b.base/'tray11').is_file():
                    shutil.copyfile(b.base/'tray11',usr/'bin/tray11')
                    (usr/'bin/tray11').chmod(0o755)
            for path in (home,home/'etc',home/'run',home/'state',home/'cache',home/'config',home/'tmp'):
                path.mkdir(mode=0o700)
                if os.getuid()==0:os.chown(path,uid,creds['group'])
            e=dict(env,**{'DISPLAY':':910','HOME':str(home),'XDG_RUNTIME_DIR':str(home/'run'),
                    'XDG_CONFIG_HOME':str(home/'config'),'XDG_CONFIG_DIRS':str(home/'etc'),
                    'XDG_CACHE_HOME':str(home/'cache'),'XDG_STATE_HOME':str(home/'state'),
                    'DBUS_SYSTEM_BUS_ADDRESS':'unix:path='+str(home/'no-system-bus'),
                    'TMPDIR':str(home/'tmp'),'XDG_CURRENT_DESKTOP':'MATE','DESKTOP_SESSION':'mate',
                    'GSETTINGS_BACKEND':'memory','GDK_BACKEND':'x11','NO_AT_BRIDGE':'1',
                    'GSETTINGS_SCHEMA_DIR':str(usr/'share/glib-2.0/schemas')})
            e.update(ips11.desktop_env(b.base))
            e['MATE_PANEL_APPLETS_DIR']=str(usr/'share/mate-panel/applets')
            e['MATE_PANEL_LAYOUTS_DIR']=str(usr/'share/mate-panel/layouts')
            e['PATH']=str(usr/'libexec/mate')+':'+e['PATH']
            e['LD_LIBRARY_PATH_64']=str(M/'lib')+':'+e['LD_LIBRARY_PATH_64']
            for app in APPS:
                result=sp.run(['ldd','-r',usr/'bin'/app],env=e,cwd=home,capture_output=True,timeout=30,**creds)
                summary['programs'][app]=dict(rc=result.returncode,out=(result.stdout+result.stderr).decode(errors='replace'))
            # Exercise GTK once independently, even if an unrelated MATE
            # dependency blocks the full private desktop.
            if (usr/'bin/tray11').is_file():
                try:
                    with (ev/(name+'-tray.log')).open('wb') as t:
                        summary['gtk_rc']=sp.run([usr/'bin/tray11'],env=e,cwd=home,stdout=t,
                            stdin=sp.DEVNULL,stderr=sp.STDOUT,timeout=10,**creds).returncode
                except sp.TimeoutExpired:summary['gtk_rc']='TIMEOUT'
            readiness(summary['programs'])
            cmd=['dbus-run-session','--','/usr/bin/python3','-Bu',usr/'bin/control11.py']
            with sp.Popen(cmd,env=e,cwd=home,stdin=sp.DEVNULL,stdout=f,stderr=sp.STDOUT,
                          start_new_session=True,**creds) as proc:
                try:
                    summary['rc']=proc.wait(timeout=62)
                finally:
                    try:
                        summary['group_before_cleanup']=members(proc.pid)
                        if summary['group_before_cleanup']:
                            os.killpg(proc.pid,signal.SIGTERM)
                            time.sleep(2)
                            if members(proc.pid):
                                os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    if proc.poll() is None:proc.kill()
                    proc.wait()
                    summary['group_remaining']=members(proc.pid)
                    summary['cleanup']='FAIL' if summary['group_remaining'] else 'PASS'
            if (summary['rc']==0 and not summary['group_before_cleanup'] and summary['cleanup']=='PASS'
                and b'MATE clean exit' in log.read_bytes()):summary['result']='PASS'
        except Exception as exc:
            summary['error']=str(exc)
            f.write(traceback.format_exc().encode())
        finally:
            (ev/(name+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
    if summary['cleanup']=='FAIL':raise ValueError('desktop process group')


if __name__=='__main__':sys.exit(child())
