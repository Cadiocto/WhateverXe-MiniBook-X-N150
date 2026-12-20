import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import jointgate12 as gate


class JointGate(unittest.TestCase):
    def test_attachment(self):
        cycle='L12 attach 0 42\nL12 unbind\nDT12 put data\nL12 detach 0 42\nL12 returned\n'
        text=cycle*2+'REBIND cyan PASS\nL12 destroy\nCLOSE PASS'
        self.assertTrue(gate.lifetime(text))
        for a,b in [('0 42','0 43'),('DT12 put','DT12 late'),('L12 returned',''),
                    ('L12 destroy','L12 destroy\nL12 destroy'),('CLOSE PASS','')]:
            with self.subTest(a=a):self.assertFalse(gate.lifetime(text.replace(a,b,1)))

    def test_input(self):
        text='XI 2.2 pad=8 usb=9\nPOINTER 0 0 held=0\nPOINTER 1023 767 held=0\n'
        for i,b in enumerate((1,-1,1,-1,3,-3,1,3,-3,-1,5,-5,4,-4,3,-3)):
            if i in (7,9):text+='POINTER 256 260 held=1\n'
            text+=f'XI2 {9 if i in (7,8) else 8} {b}\nCORE {b}\n'
        text+='VUID XI2 double right drag wheel peer ENODEV PASS'
        self.assertTrue(gate.sequence(text))
        for n in ('XI2 9 -3','CORE -3','held=1','usb=9','PASS'):
            self.assertFalse(gate.sequence(text.replace(n,'lost',1)))

    def test_thread(self):
        self.assertTrue(gate.thread_errno('U ___errno@SUNW_0.7'))
        self.assertFalse(gate.thread_errno('U errno@SUNW_0.7'))
        self.assertFalse(gate.thread_errno('U ___errno\nU errno'))

    def test_combined(self):
        r=dict(desktop=[dict(result='PASS',loaded=dict.fromkeys('abcd',True),present=dict(frames=8))]*2,
               ddx='PASS',xi2=dict(result='PASS',replay=True,loaded=True,client=0),
               mesa=[dict(mode=m,session=i,result='PASS',frames=8,raster=2048,
                     scissor_mismatch=[10 if m=='reference' else 0,0])
                     for i in [1,2] for m in ['reference','candidate']])
        self.assertTrue(all(gate.verdict(r).values()))
        for k in ['xi2','desktop','mesa']:
            t=copy.deepcopy(r)
            (t[k] if k=='xi2' else t[k][-1])['result']='FAIL'
            self.assertEqual(list(gate.verdict(t).values()).count(False),1)
