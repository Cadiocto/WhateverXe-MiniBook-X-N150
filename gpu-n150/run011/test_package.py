import sys,struct,unittest
from pathlib import Path
import package11 as k
import native11


class NativePackage(unittest.TestCase):
    def test_components(self):
        names=list(k.p.NATIVE)+[k.p.INPUT+n for n in k.p.DDX]+[k.p.DATA]
        for n in names:
            self.assertIn(Path(n).name,k.ROLES)
            self.assertNotEqual(native11.source(n),'joint9')
        self.assertEqual(native11.source('lib/dri/iHD_drv_video.so'),'media')
        self.assertEqual(native11.source('lib/dri/iris_dri.so'),'mesa-26.2.7')
        self.assertEqual(native11.source(k.p.INPUT+'mouse_drv.so'),'xf86-input-mouse-1.9.5')

    def test_mapped_paths(self):
        b=bytearray(300)
        b[:6]=b'\x7fELF\x02\x01'
        b[18:20]=b'\x3e\x00'
        struct.pack_into('<Q',b,32,64)
        struct.pack_into('<HH',b,54,56,2)
        struct.pack_into('<IIQQQQ',b,64,1,4,200,0,0,40)
        struct.pack_into('<IIQQQQ',b,120,0x6474e552,4,200,0,0,40)
        b[205:217]=b'virtual.conf'
        b[245:257]=b'/relocated9/'
        self.assertEqual(k.elf(b),dict(pt_gnu_relro=True,build_path_literals=['virtual.conf']))
        with self.assertRaises(ValueError):k.target_elf(b)
        b[205:217]=b'/relocated9/'
        with self.assertRaises(ValueError):k.target_elf(b)
        b[205:217]=b'            '
        self.assertEqual(k.target_elf(b)['build_path_literals'],[])
        struct.pack_into('<I',b,120,0)
        self.assertFalse(k.elf(b)['pt_gnu_relro'])
        for bad in [b[:230],b'X'+b[1:],b[:18]+b'\x03'+b[19:]]:
            with self.assertRaises(ValueError):k.elf(bad)

    def test_source_can_be_proved(self):
        self.assertEqual(k.sha(k.p.HERE/'upstream/sun_mouse.c'),k.SUN)
        self.assertEqual(set(native11.DDX),set(k.p.DDX))
