from copy import deepcopy
import unittest
from playback import compare


def pair():
    base = dict(source='synthetic',kind='video',codec='AV1',profile='main',client='browser',
                backend='software',clip_sha256='1'*64,offset_us=0,logical_cpus=4,
                client_version='fixture',continuous=True,refresh=[50,1],fps=[24,1],
                geometry=[1920,1200],power='test',composition='fixture',
                cpu_us=[[0,0],[1000000,2000000]],video=[[0,0,0],[24,0,0]])
    other = deepcopy(base)
    other.update(backend='vaapi',cpu_us=[[0,0],[1000000,1000000]])
    return base,other


class Playback(unittest.TestCase):
    def test_fractional_cadence_all_clients(self):
        for codec in ('H264','HEVC','VP9','AV1'):
            for client in ('browser','player'):
                a,b = pair()
                for row in (a,b):
                    row.update(codec=codec,client=client)
                r = compare(a,b)
                self.assertEqual(r['cpu_machine_delta_pp'],-25)
                self.assertEqual(r['vblanks_per_source_frame'],'25/12')
                self.assertEqual(r['acceleration'],'UNVERIFIED')
                self.assertFalse(r['source_above_scanout'])

    def test_cadence_does_not_invent_drops(self):
        a,b = pair()
        for row in (a,b):
            row.update(fps=[60000,1001],video=[[0,0,0],[60,0,0]])
        r = compare(a,b)
        self.assertTrue(r['source_above_scanout'])
        self.assertEqual(r['trial']['dropped'],0)

    def test_mixed_or_discontinuous(self):
        for k,v in [('source','measurement'),('client','player'),('fps',[25,1]),
                    ('offset_us',1),('power','battery'),('continuous',False),
                    ('refresh',[60,1]),('backend','software'),('clip_sha256','2'*64),
                    ('video',[[0,0,0],[23,1,0]]),('cpu_us',[[0,0],[999999,20]])]:
            a,b = pair()
            b[k] = v
            with self.assertRaises(ValueError):
                compare(a,b)

    def test_unknown_frequency(self):
        for invalid in ([0,1],[1,0],[True,1],[1],None):
            a,b = pair()
            a['refresh']=b['refresh']=invalid
            with self.assertRaises(ValueError):
                compare(a,b)
