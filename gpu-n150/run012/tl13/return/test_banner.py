"""Reproduce a subsecond kernel banner hidden by 1.2 s sampling."""
from pathlib import Path
import tempfile
import sys
import time
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tl11/recovery/lab'))
import return_vm as vm


class Test(unittest.TestCase):
    def simulate(self,show_kernel=True,panic=False):
        menu='Welcome to OpenIndiana'
        later='Last login: yesterday\nroot@openindiana:~#'
        early='SunOS Release 5.11'
        # The old observer sees only loader and login history.
        self.assertNotIn('kernel',vm.markers(menu)|vm.markers(later))
        data={}
        seen=set()
        calls=[]
        def qmp(proc,cmd,filename):
            self.assertEqual(cmd,'screendump')
            i=len(calls)
            calls.append(i)
            value=menu if i==0 else early if i==1 and show_kernel else later
            if i>=2 and panic:
                value='panic: stopped'
            Path(filename).write_text(value)
        def ocr(path,mode):
            text=Path(path).read_text()
            if text==early:
                time.sleep(.23)
                if mode==6:
                    return 'unrecognized'
            return text
        with tempfile.TemporaryDirectory() as td,patch.object(vm,'qmp',side_effect=qmp),\
            patch.object(vm,'ocr',side_effect=ocr),patch.object(vm,'live_guest',return_value=True):
            ok=vm.watch_kernel(None,Path(td),data,seen,time.monotonic()+.85)
            self.assertFalse(list(Path(td).iterdir()))
        self.assertNotIn('console-session',seen)
        self.assertNotIn('login',seen)
        return ok,seen

    def test_short(self):
        ok,seen=self.simulate()
        self.assertTrue(ok)
        self.assertTrue({'kernel','os'}<=seen)

    def test_missing(self):
        ok,seen=self.simulate(show_kernel=False)
        self.assertFalse(ok)
        self.assertNotIn('kernel',seen)

    def test_panic(self):
        ok,seen=self.simulate(panic=True)
        self.assertFalse(ok)
        self.assertIn('panic',seen)


if __name__=='__main__':
    unittest.main(verbosity=2)
