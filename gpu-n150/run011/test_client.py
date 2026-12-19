from pathlib import Path
import tempfile,unittest
from client11 import generate,pixels,verify


def transcript():
    out=['FOCUS RESIZE EXPOSE XTEST-POINTER PASS','PRESENT version=1.0']
    for n in range(1,9):
        p=3+n%2
        events=[f'IDLE {n} {p}',f'COMPLETE {n} {p} {n+100} {n}']
        if n%2:events.reverse()
        out.extend([f'SUBMIT {n} {p}',*events,f'RELEASE {n} {p} {n*0x010509:06x}'])
    return '\n'.join(out+list(pixels()))


class Desktop(unittest.TestCase):
    def test_insert(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'client.c'
            generate(f)
            self.assertIn('XGetImage magenta PASS',f.read_text())
            self.assertIn('present11(root)',f.read_text())

    def test_channels_flip_and_previous_frame(self):
        t=transcript()
        self.assertEqual(verify(t)['pixels'],10)
        for key,value in [('ff0000 ff0000','ff0000 0000ff'),('0 0 31 ff0000','0 0 0 ff0000'),
                          ('1 0 0 31 00ff00 00ff00','1 0 0 31 ff0000 ff0000')]:
            self.assertIn(key,t)
            with self.assertRaises(ValueError):verify(t.replace(key,value,1))

    def test_event_damage(self):
        t=transcript()
        for key,value in [('IDLE 1 4','IDLE 1 3'),('IDLE 1 4',''),('COMPLETE 8 3','COMPLETE 7 3'),
                          ('RELEASE 1','SUBMIT 1'),('108 8','108 2'),('SUBMIT 3 4','SUBMIT 3 5')]:
            self.assertIn(key,t)
            with self.assertRaises(ValueError):verify(t.replace(key,value,1))
