import os,sys,subprocess as sp,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import desktop12 as d, seat12


class Seat(unittest.TestCase):
    def test_scoped(self):
        target=seat12.RULE['match']
        other=dict(target,**{'info.solaris.driver':'usb','input.device':'virtual-usb'})
        pad,usb=seat12.select([target,other])
        self.assertEqual(pad.pop('PreserveButtonEdges'),'1')
        self.assertEqual(pad,usb)

    def test_refuse_ambiguous(self):
        m=seat12.RULE['match']
        for k in m:
            row=dict(m)
            row[k]='other'
            with self.subTest(k=k),self.assertRaises(ValueError):seat12.select([row])
        with self.assertRaises(ValueError):seat12.select([m,m])

    def test_derived_seat(self):
        config=seat12.configure((d.GPU/'run010/virtual.conf').read_text())
        self.assertNotIn('/dev/',config)
        self.assertEqual(config.count('PreserveButtonEdges'),1)
        self.assertEqual(config.count('Driver "mouse"'),2)
        self.assertIn('Option "AutoAddDevices" "false"',config)
        self.assertNotIn('Xvfb',d.arguments(d.ROOT/'desk-1',4)[0])

    def test_build_adapter(self):
        with tempfile.TemporaryDirectory() as h:
            p=Path(h)/'sun_mouse.c'
            p.write_bytes((d.OLD/'upstream/sun_mouse.c').read_bytes())
            sp.run(['git','apply','--no-index',d.OLD/'vuid-edges.diff'],cwd=h,check=True)
            self.assertEqual(d.sha(p),'ab5bbf5afd52c8c0cd7ec413f3464d8ccffa1a7ed87900e6a05fe5a17e0ad39a')
            trial=seat12.adapter(p.read_text())
            self.assertEqual(trial.count('return on12('),1)
            self.assertNotIn('ioctl(pInfo->fd, VUIDSFORMAT',trial)
            self.assertIn('xf86SetIntOption(pInfo->options, "PreserveButtonEdges", 0) == 1',trial)
