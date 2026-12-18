from panel import describe, physical
from fractions import Fraction
from struct import pack_into
import unittest
import test_witness as reference
from test_vbt import fixture,seq,section


class Panel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reference.Witness.setUpClass()
        cls.addClassCleanup(reference.Witness.doClassCleanups)

    def test_paired_decoding(self):
        for i in range(6):
            for turn in range(4):
                raw=fixture(reference.artificial(i,turn),256)
                p=describe(raw)
                w=reference.Witness().decode(raw)
                self.assertEqual((p.index,*p.active,p.lanes,p.mounting),(*w[:3],*w[6:8]))
                self.assertEqual(p.pps_us,w[8:13])
                self.assertEqual((p.pwm.frequency,p.pwm.minimum,p.pwm.initial,8,p.pauses_us),w[13:])
                self.assertEqual(p.hz,Fraction(w[3]*1000,w[4]*w[5]))
                self.assertFalse(p.permitted)

    def test_selection_and_bounds(self):
        for row,offset,value in [(0,4,0),(0,21,0),(0,8,2),(2,0,5),(2,113,3),(2,257,16),
                                 (2,193,65),(2,130,1),(3,6,8),(3,23,1),(3,94,1),
                                 (3,104,1),(3,733,255),(3,2,0x94)]:
            data=reference.artificial()
            data[row][1][offset]=value
            with self.assertRaises(ValueError):
                describe(fixture(data,256))
        for row in (0,2):
            for n in range(len(reference.artificial()[row][1])):
                data=reference.artificial()
                del data[row][1][n:]
                with self.assertRaises(ValueError):
                    describe(fixture(data,256))

    def test_conflict_after_v3(self):
        data=reference.artificial()
        for version in (229,235,257):
            with self.assertRaises(ValueError):
                describe(fixture(data,version))
        for extra in (41,42):
            with self.assertRaises(ValueError):
                describe(fixture(data+[(extra,b'x')],256))
        data[0][1].extend(data[0][1][5:])
        with self.assertRaises(ValueError):
            describe(fixture(data,256))

    def test_wait_only_profile(self):
        for bad in [bytes.fromhex('01 01 00 00'),bytes.fromhex('02 04 ffffffff 00'),
                    bytes.fromhex('03 03 000100 00')]:
            data=reference.artificial()
            data[4]=(53,section(seq(0,bad)))
            with self.assertRaises(ValueError):
                describe(fixture(data,256))

    def test_pwm_limits(self):
        for low in (False,True):
            data=reference.artificial()
            data[2][1][1]|=int(low)<<2
            pwm=describe(fixture(data,256)).pwm
            self.assertEqual(pwm.low,low)
            duties=[pwm.scale(i,65535) for i in range(65536)]
            self.assertEqual(duties,sorted(duties))
            self.assertEqual((duties[0],duties[1],duties[-1]),(0,11*257,65535))
            for bad in ((-1,1),(True,1),(65536,1),(1,0),(1,0xffffffff)):
                with self.assertRaises(ValueError):
                    pwm.scale(*bad)

    def test_unique_orientation(self):
        from batch import prepare
        from test_safety import screen
        for owner in ('rotfb','composition','plane'):
            for x,y in [(0,0),(1919,0),(0,1199),(1919,1199),(960,600)]:
                px,py=physical(x,y,(owner,))
                self.assertEqual(screen.transform('panel-absolute',px,py),(x,y))
                self.assertLessEqual(py*4800+px*4+4,9216000)
        self.assertEqual(screen.transform('relative',-5,1),(-5,1))
        for owners in [(),('rotfb','plane'),('plane','plane'),('unknown',)]:
            with self.assertRaises(ValueError):
                physical(0,0,owners)

    def test_raster_inverse(self):
        from batch import prepare
        from test_safety import screen
        visited=bytearray(1200*1920)
        for y in range(1200):
            for x in range(1920):
                px,py=physical(x,y,('plane',))
                i=py*1200+px
                if visited[i] or screen.transform('panel-absolute',px,py)!=(x,y):
                    self.fail((x,y,px,py))
                visited[i]=1
        self.assertEqual(visited.count(1),2304000)

    def test_total_extent_against_reference(self):
        for slot in (0,5):
            for shift,active in [(6,1200),(14,1920)]:
                for total in (65535,65536,65537,active+65535):
                    with self.subTest(slot=slot,axis=shift,total=total):
                        data=reference.artificial(slot)
                        dt=bytearray(data[5][1])
                        pack_into('<H',dt,2+28*slot+shift,total-active)
                        data[5]=(58,bytes(dt))
                        raw=fixture(data,256)
                        witness=reference.Witness().decode(raw)
                        if total>65536:
                            self.assertIsNone(witness)
                            with self.assertRaises(ValueError):
                                describe(raw)
                        else:
                            self.assertIsNotNone(witness)
                            p=describe(raw)
                            self.assertEqual(p.hz,Fraction(witness[3]*1000,witness[4]*witness[5]))
                            self.assertFalse(p.permitted)
