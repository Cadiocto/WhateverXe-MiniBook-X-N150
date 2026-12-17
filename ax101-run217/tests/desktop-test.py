import os,shlex,signal,time,subprocess
from fixtures import *
from gi.repository import Gio
from unittest.mock import patch
def run(home):
    os.environ.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'))
    script=home/'start'
    script.write_text('#!/bin/sh\nexec /usr/bin/python3 -I -B '+shlex.quote(str(Path(__file__).absolute().with_name('launch.py')))+' "$@"\n')
    script.chmod(0o700)
    show=home/'Рабочий стол/AX101-WiFi.desktop'
    auto=home/desktop.AUTO
    for p in (show,auto):
        p.parent.mkdir(parents=True)
        p.write_text(desktop.entry(p==auto).replace(desktop.EXEC,str(script)))
        p.chmod(0o755)
    events=home/'events'
    events.touch()
    def pids(key):
        return [int(r.split()[0]) for r in events.read_text().splitlines() if r.endswith(' '+key)]
    def launch(p=show):
        g=Gio.DesktopAppInfo.new_from_filename(str(p))
        assert not g.get_boolean('Terminal') and g.launch([],None)
    def check(key,total):
        for i in range(300):
            if len(pids(key))>=total:
                return pids(key)[-1]
            time.sleep(.025)
        raise AssertionError((key,total,events.read_text()[-500:]))
    launch(auto)
    main=check('background',1)
    assert not pids('shown')
    for n in range(10):
        launch()
        assert check('shown',n+1)==main
        check('done0',n+1)
    for n in range(10):
        launch()
    check('done0',20)
    assert pids('controller')==[main] and set(pids('shown'))=={main}
    print('IPC-02/04: background autostart, 10 sequential + 10 concurrent launches PASS',flush=True)
    (home/'exit').touch()
    check('done0',21)
    for n in range(10):
        launch()
        pid=check('foreground',n+1)
        assert pid==pids('controller')[-1]
        (home/'exit').touch()
        check('done0',22+n)
    print('IPC-01: 10 Gio.DesktopAppInfo.launch -> window -> GTK Exit cycles PASS',flush=True)
    launch()
    pid=check('foreground',11)
    os.kill(pid,signal.SIGKILL)
    time.sleep(.2)
    launch()
    new=check('foreground',12)
    assert new!=pid
    (home/'exit').touch()
    check('done0',32)
    assert len(pids('controller'))==13 and 'unexpected-' not in events.read_text()
    lock=desktop.Instance(home/'ipc')
    assert lock.start(False)
    proc=subprocess.Popen([sys.executable,'-I','-c',"""import sys
sys.path.insert(0,sys.argv[1])
from desktop import Instance
from pathlib import Path
for n in range(200):
    a=Instance(Path(sys.argv[2]))
    assert a.start(True,2)==False
    a.release()
""",sys.path[0],str(home/'ipc')])
    count=0
    while proc.poll() is None:
        count+=int(lock.requested())
        time.sleep(.002)
    assert proc.returncode==0 and count==200
    lock.release()
    with patch('desktop.os.getuid',return_value=os.getuid()+1):
        try:
            desktop.Instance(home/'ipc')
        except PermissionError:
            pass
        else:
            raise AssertionError()
    print('IPC-03: SIGKILL recovery, 200 interprocess requests, wrong owner rejected (mock UID), no disconnect PASS')
with tempfile.TemporaryDirectory() as td:
    run(Path(td))
