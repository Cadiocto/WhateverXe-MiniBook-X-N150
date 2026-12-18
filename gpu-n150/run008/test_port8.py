import io
import tempfile
from pathlib import Path
import unittest
from port import edit


class Anchor(unittest.TestCase):
    def test_exact_or_reject(self):
        with tempfile.TemporaryDirectory() as work:
            p = Path(work)/'fixture'
            p.write_text('a\nb\n')
            log = io.StringIO()
            for before in ('c','\n'):
                with self.assertRaises(ValueError):
                    edit(p,[('a','d'),(before,'e')],log)
                self.assertEqual(p.read_text(),'a\nb\n')
            edit(p,[('a','d')],log)
            self.assertEqual(p.read_text(),'d\nb\n')
            self.assertIn('+d',log.getvalue())
