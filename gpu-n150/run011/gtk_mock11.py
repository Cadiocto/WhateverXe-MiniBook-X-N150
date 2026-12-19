"""Private GI status icon probe. No network client, user bus or saved profile."""
from pathlib import Path
import os,sys,stat
ROOT=Path('/var/tmp/oi-gpu.native/components')
home=Path(os.environ.get('HOME',''))
if (not sys.platform.startswith('sunos') or not os.getuid() or not sys.flags.isolated or
        os.environ.get('DISPLAY')!=':910' or not os.environ.get('DBUS_SESSION_BUS_ADDRESS') or
        home not in (ROOT/'desk-1',ROOT/'desk-2') or home.is_symlink() or
        home.stat().st_uid!=os.getuid() or stat.S_IMODE(home.stat().st_mode)!=0o700 or
        not os.path.samestat(home.stat(),os.stat('.'))):
    raise SystemExit(2)
print('PRIVATE HOME',home.name,'owner/mode/identity PASS',flush=True)
vendor=ROOT/'mate/usr/lib/python3.9/vendor-packages'
sys.path.insert(0,str(vendor))
import gi
if Path(gi.__file__)!=vendor/'gi/__init__.py':raise SystemExit(3)
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gtk,GLib,Gdk,GdkPixbuf,Pango,Gio
print('PRIVATE GI',gi.__version__,'GTK',Gtk.get_major_version(),Gtk.get_minor_version(),flush=True)
icon=Gtk.StatusIcon.new_from_icon_name('network-wireless')
observed=[]
icon.connect('activate',lambda *_:observed.append('activate'))
icon.connect('popup-menu',lambda obj,button,t:observed.append('popup') if button==3 else None)
icon.set_visible(True)
def done():
    Gtk.main_quit()
    return False
GLib.timeout_add(2000,done)
Gtk.main()
icon.emit('activate')
icon.emit('popup-menu',3,0)
ok=icon.is_embedded() and observed==['activate','popup']
icon.set_visible(False)
if not ok:raise SystemExit(4)
print('PRIVATE GTK3 XEmbed activation=1 popup=1 PASS')
