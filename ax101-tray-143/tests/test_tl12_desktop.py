"""Nonstandard Exec stays untouched, including the installer fork boundary."""
import os,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import nullcontext
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import update as u

def exercise(home):
    desk=home/'Рабочий стол'
    desk.mkdir(mode=0o700)
    auto=(home/u.AUTO).parent
    auto.mkdir(mode=0o700,parents=True)
    cfg=home/'.config/user-dirs.dirs'
    cfg.write_text('XDG_DESKTOP_DIR="$HOME/Рабочий стол"\n')
    cfg.chmod(0o600)
    p=desk/'AX101-WiFi.desktop'
    marker=home/'canary'
    normal='[Desktop Entry]\nType=Application\nName=AX101 Wi-Fi\nExec=/usr/local/lib/ax101/tray\n'
    user=SimpleNamespace(pw_uid=os.getuid(),pw_gid=os.getgid())
    def forked():
        # No privilege needed on the test stand. Keep real fork, setgid,
        # setuid (same uid), chdir, waitpid and the diagnostic boundary.
        with (patch.object(u.os,'setgroups',return_value=None) if os.getuid() else nullcontext()):
            return u.as_user(user,lambda:u.find_desktop(home))
    def snapshot():
        return {f:(f.read_bytes(),f.stat().st_mode,f.stat().st_ino) for f in home.rglob('*') if f.is_file()}
    for reason,content in [('unknown',normal.split('Exec=')[0]+'Exec=/usr/bin/sh -c "touch '+str(marker)+'"\n'),
                           ('duplicate',normal+'Exec=/bin/false\n'),
                           ('autostart',normal)]:
        p.write_text(content)
        extra=auto/'AX101-extra.desktop'
        if reason=='autostart':
            extra.write_text(normal)
        before=snapshot()
        for fn in (lambda:u.find_desktop(home),forked):
            try:
                fn()
            except u.LauncherConflict as e:
                assert 'unknown desktop Exec' in str(e) and 'duplicate autostart' in str(e)
                assert str(home) not in str(e) and 'canary' not in str(e)
            else:
                raise AssertionError(reason)
            assert not marker.exists() and snapshot()==before
        print(reason,'direct + fork: specific refusal, no replacement, no execution PASS')
        if extra.exists():
            extra.unlink()
    assert forked()==str(p.relative_to(home))
    print('known launcher accepted PASS; uid',os.getuid(),'setgroups mocked:',bool(os.getuid()))

with tempfile.TemporaryDirectory() as d:
    exercise(Path(d).resolve())
