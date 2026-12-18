"""Production paths, isolated fixtures, no real network."""
from fixtures import Sim,A,B,C,D,E,ap,row,manager,storage,axio,telemetry
from test_rc2 import live
from unittest.mock import patch,Mock
import unittest, tempfile, time
import survey,reach,priv

class Faults(unittest.TestCase):
    def test_console(self):
        for line,expected in [('fatal firmware error','fw_fatal'),
                ('could not remove STA (error 11)','sta_remove'),
                ('ax220 fault total=2 burst=1 queues=512 cmd=200','fw_fault'),
                ('ax220 recovery fw=1 err=16 held=1','fw_recovery'),
                ('RC4.148 ax216 alive attempt=1 err=0','alive')]:
            data=telemetry.clean(dict(event='kernel',**telemetry.parse_kernel(
                'Dec 18 16:08:32 test iwx0: '+line+' secret=12345678')))
            self.assertEqual(data['phase'],expected)
            self.assertNotIn('secret',str(data))
            if expected=='sta_remove':
                self.assertEqual(data['err'],11)
            if expected=='alive':
                self.assertEqual(data['module'],148)
            if expected=='fw_fault':
                self.assertEqual(data['queues'],512)
        self.assertFalse(telemetry.parse_kernel('test sd0: fatal firmware error'))

    def test_console_gap(self):
        d=survey.fault(lambda n:'148-1-18-1-0-1-0' if n=='_ax220_fault' else '')
        event=telemetry.clean(dict(event='sample',**telemetry.flatten(live(**d))))
        self.assertEqual((event['fw_faults'],event['sta_errors']),(1,1))
        self.assertTrue(event['local_ready'])
        for key in ('fw_dead','fw_hold'):
            self.assertFalse(axio.usable(live(**{key:1})))

    def test_invalid_fault(self):
        for v in ('146','148-1-1-0-0-1','148-0-0-0-2-2-0','148-4294967296-0-0-0-0-0'):
            with self.assertRaises(ValueError):
                survey.fault(lambda n:v)

if __name__=='__main__':
    unittest.main(verbosity=2)
