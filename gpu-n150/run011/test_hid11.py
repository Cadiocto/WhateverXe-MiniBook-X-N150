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
