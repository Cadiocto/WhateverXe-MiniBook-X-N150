import json,tempfile,sys,unittest
from pathlib import Path
import witness11 as w
sys.path.insert(0,str(w.GPU/'ci'))
from request_input import read_request,RequestError


class Witness(unittest.TestCase):
    def test_scopes(self):
        for stage,scope in [('R11-P01','INVENTORY'),('R11-P02','INVENTORY'),('R11-P03','INVENTORY'),
                            ('R11-P04','INVENTORY'),('R11-P05','INVENTORY'),('R11-P06','INVENTORY'),('R11-P07','INVENTORY'),('R11-P08','INVENTORY'),('R11-P09','INVENTORY'),('R11-P10','INVENTORY'),('R11-P11','INVENTORY'),
                            ('R11-N01','PROFILES'),('R11-N02','PROFILES')]:
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'request.json'
                data=dict(stage=stage,scope=scope,reason='test')
                f.write_text(json.dumps(data))
                self.assertEqual(read_request(f),data)
                for bad in [dict(scope='TABLES'),dict(reason=''),dict(extra=1),dict(stage='R11-P99')]:
                    f.write_text(json.dumps({**data,**bad}))
                    with self.assertRaises(RequestError):read_request(f)

    def test_native_headers(self):
        self.assertEqual(w.PINS['sys/sdt.h'],w.sdk11.SDT)
        self.assertEqual(set(w.HEADERS),set(w.PINS))
        self.assertEqual(set(w.abi11.PROVIDERS),{'genunix','gfx_private','unix','specfs'})

    def test_symbol_index(self):
        table='  [0] control (61) returns: 9 args: (14, 17)\n'
        self.assertEqual(w.abi11.functions(table,{61:'control'}),{'control':[9,[14,17]]})
        self.assertEqual(w.abi11.functions(table,{61:'other'}),{})
        self.assertEqual(w.abi11.functions(table,{62:'control'}),{})
