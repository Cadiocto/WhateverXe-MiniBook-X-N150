"""Desktop integration fixture. Real startup and event loop, fake iwx0 only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixtures import *
import tray
from gi.repository import GLib
home=Path.home()
def rec(text):
    with (home/'events').open('a') as f:
        print(os.getpid(),text,file=f)
class Adapter(manager.Manager):
    def __init__(self,*args):
        super().__init__(*args)
        self.call=self.fake
        self.smf_due=1e11
        rec('controller')
    def fake(self,name,**kw):
        if name=='status':
            return dict(rc=0,state=state(A,True))
        if name=='scan':
            return dict(rc=0,aps=APS)
        rec('unexpected-'+name)
        return dict(rc=1)

class Window(tray.Tray):
    def __init__(self,*args):
        super().__init__(*args)
        orig=self.views.full
        def show(*a):
            orig(*a)
            assert self.views.window.get_visible()
            rec('shown')
        self.views.full=show
        def poll():
            if not getattr(self,'first',False):
                rec('foreground' if self.views.window.get_visible() else 'background')
                self.first=True
            if (home/'exit').exists():
                (home/'exit').unlink()
                b=self.views.window.get_child().get_children()[0].get_children()[-1]
                b.clicked()
                return False
            return True
        GLib.timeout_add(60,poll)
tray.Tray=Window
rc=tray.main(sys.argv[1:],Adapter)
rec('done'+str(rc))
sys.exit(rc)
