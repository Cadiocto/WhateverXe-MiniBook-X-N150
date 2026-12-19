from pathlib import Path
import tempfile,unittest
import hid11 as h


class HID(unittest.TestCase):
    def test_exact_input(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.assertEqual(h.copy(root),h.PINS)
            self.assertEqual([p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()],[h.HID])
            data=(root/h.HID).read_text()
            for word in ('HIDIOCKMGDIRECT','HIDIOCKMSDIRECT'):
                self.assertIn(word,data)
            with self.assertRaises(FileExistsError):h.copy(root)

    def test_missing_and_modified(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            dest=root/'dest'
            with self.assertRaises(FileNotFoundError):h.copy(dest,root)
            h.copy(root)
            (root/h.LICENSE).write_bytes((h.BASE/h.LICENSE).read_bytes())
            with (root/h.HID).open('ab') as f:f.write(b'X')
            with self.assertRaises(ValueError):h.copy(dest,root)
            self.assertFalse(dest.exists())

    def test_ddx_gate(self):
        import inspect11 as i
        from copy import deepcopy
        row=dict(blocked={},features={'CONFIG_HAL':True},abi=dict(i.p.DDX),
                 vuid_source=i.input11.SUN,hid_build_input=h.PINS,
                 kbd_deps=['private/include/xorg/'+h.HID],
                 files={i.p.XKB+'rules/base':dict(sha256=i.RULES)})
        i.input_proof(row)
        for k,bad in [('blocked',{'kbd':'missing'}),('abi',{'kbd_drv.so':{}}),
                      ('vuid_source','a'),('hid_build_input',{}),('kbd_deps',['/usr/include/'+h.HID]),
                      ('features',{'CONFIG_HAL':False}),('files',{i.p.XKB+'rules/base':{'sha256':'0'}})]:
            v=deepcopy(row)
            v[k]=bad
            with self.assertRaises(ValueError):i.input_proof(v)
