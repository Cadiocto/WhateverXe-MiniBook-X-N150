import tempfile,unittest
from pathlib import Path
import gaps11 as g


class Coverage(unittest.TestCase):
    def test_exact_files(self):
        report=g.read(g.HERE.parent/'evidence/run011/gaps.json')
        self.assertEqual(len(g.THUNKS),12)
        self.assertEqual(len(g.DECLARED),14)
        self.assertEqual(set(report['names']),g.THUNKS|g.DECLARED)
        for key,names in g.HEADERS.items():
            name='sys/'+key+'.h'
            p=g.REFERENCE/name
            r=report['headers'][name]
            self.assertEqual((r['sha256'],r['blob']),(g.sha(p),g.oid(p.read_bytes())))
            for n,row in g.declarations(p,names).items():
                saved=report['names'][n]
                self.assertEqual((saved['file'],saved['line'],saved['declaration']),
                                 (name,row['line'],row['declaration']))
        self.assertEqual(report['runtime_abi'],'UNVERIFIED')

    def test_reject_ambiguous_or_absent(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'control.h'
            for data in ['extern int get(int);\n'*2,'// int get(int);\n','extern int forget(int);\n']:
                f.write_text(data)
                with self.assertRaises(ValueError):g.declarations(f,('get',))
