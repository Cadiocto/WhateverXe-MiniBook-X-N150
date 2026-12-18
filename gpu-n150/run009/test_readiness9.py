from pathlib import Path
import tempfile,unittest
import readiness9


class Definitions(unittest.TestCase):
    def test_require_match(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            (path/'display').mkdir()
            (path/'display-readelf-symbols.txt').write_text('12: 00ff 8 FUNC GLOBAL DEFAULT 1 icl_dsi_init\n')
            native=path/'display/elfdump-s.txt'
            line='[12] 0xff 0x8 FUNC GLOB D 1 .text icl_dsi_init\n'
            native.write_text(line)
            self.assertEqual(readiness9.read(path,'display'),[('icl_dsi_init',255,8)])
            for before,after in [('0xff','0xfe'),('0x8','0xb'),('.text','UNDEF'),('icl','other')]:
                with self.subTest(field=before),self.assertRaises(ValueError):
                    native.write_text(line.replace(before,after))
                    readiness9.read(path,'display')
            with self.assertRaises(ValueError):
                native.write_text(line+line)
                readiness9.read(path,'display')
