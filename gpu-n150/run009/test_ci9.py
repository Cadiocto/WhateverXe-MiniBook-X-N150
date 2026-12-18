import copy,json,tempfile,sys,unittest
from pathlib import Path
from contract import PC,VA,GPU,ROOT,STEPS,check_plan,check_pc
sys.path.insert(0,str(GPU/'ci'))
from request_input import read_request, RequestError


class Qualification(unittest.TestCase):
    def setUp(self):
        self.rows={k:dict(status='PASS',rc=0) for k in STEPS}
        self.rows['final']['pkg']={**PC,**VA}
        self.pc={k:dict(dir=ROOT/'prefix/lib/pkgconfig',lib=ROOT/'prefix/lib',version=v)
                 for k,v in PC.items()}

    def test_orders(self):
        check_plan('UNIFIED',self.rows)
        self.assertLess(STEPS.index('mesa'),STEPS.index('xorg'))
        self.assertLess(STEPS.index('mesa'),STEPS.index('va_x11'))
        keys=STEPS.copy()
        keys.remove('mesa')
        keys.insert(keys.index('va_x11')+1,'mesa')
        with self.assertRaises(ValueError):
            check_plan('UNIFIED',{k:self.rows[k] for k in keys})

    def test_profile(self):
        with self.assertRaises(ValueError):
            check_plan('ABC',self.rows)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'request.json'
            for stage,scope in [('R9-U01','ABC'),('R9-U00','UNIFIED'),('R9-U01','AB')]:
                f.write_text(json.dumps(dict(stage=stage,scope=scope)))
                with self.assertRaises(RequestError):
                    read_request(f)
            f.write_text('{"stage":"R9-U01","scope":"UNIFIED"}')
            self.assertEqual(read_request(f)['scope'],'UNIFIED')
        self.assertEqual(read_request(GPU/'evidence/run009/R8-S10-request.json')['stage'],'R8-S10')

    def test_version(self):
        self.rows['final']['pkg']['gl']='21.3.9'
        with self.assertRaises(ValueError):
            check_plan('UNIFIED',self.rows)

    def test_path(self):
        check_pc(self.pc,ROOT/'prefix',PC)
        for key in ('lib','dir'):
            for path in ('/usr/lib/amd64','/var/tmp/fake/prefix/lib'):
                altered=copy.deepcopy(self.pc)
                altered['egl'][key]=path
                with self.assertRaises(ValueError):
                    check_pc(altered,ROOT/'prefix',PC)

    def test_missing(self):
        for name in STEPS:
            with self.assertRaises(ValueError):
                check_plan('UNIFIED',{k:v for k,v in self.rows.items() if k!=name})

    def test_false_success(self):
        for state in [dict(rc=1),dict(error='FAIL'),dict(status='IN PROGRESS')]:
            rows=copy.deepcopy(self.rows)
            rows['media'].update(state)
            with self.assertRaises(ValueError):
                check_plan('UNIFIED',rows)
