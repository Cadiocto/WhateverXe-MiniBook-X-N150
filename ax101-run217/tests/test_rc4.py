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

class Paths(unittest.TestCase):
    def runprobe(self,positive=('internet','internet'),path='iwx',dns='8.8.8.8',tls='internet',**kw):
        with patch('reach.sys.platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']), \
                patch('reach.one',side_effect=positive),patch('reach.route',return_value=path), \
                patch('reach.system',return_value=dns),patch('reach.tls',return_value=tls), \
                patch('reach.resolve',return_value='8.8.8.8'),patch('reach.command',return_value=(0,'')):
            return reach.check(live(**kw))

    def test_single_204(self):
        for other in ('dns_down','unknown','unreachable'):
            for pair in ((other,'internet'),('internet',other)):
                self.assertEqual(self.runprobe(pair)['probe'],'partial')
    def test_nss_required(self):
        self.assertEqual(self.runprobe(dns=None)['probe'],'dns_down')
        self.assertEqual(self.runprobe(dns='')['probe'],'unknown')
    def test_filtered_web(self):
        self.assertEqual(self.runprobe(tls='unreachable')['probe'],'partial')
    def test_certificate(self):
        self.assertEqual(self.runprobe(tls='tls_error')['probe'],'tls_error')
    def test_dhcp_servers_may_differ(self):
        self.assertEqual(self.runprobe(dns_match=False)['web_ok'],3)
        self.assertEqual(self.runprobe(dns_match=False)['probe'],'internet')
    def test_vpn(self):
        for path in ('other_route','unknown'):
            self.assertEqual(self.runprobe(path=path)['probe'],path)
    def test_no_port(self):
        self.assertEqual(self.runprobe(port_valid=False)['probe'],'offline')
    def test_numeric_egress(self):
        for value,path in [('iwx0','iwx'),('tun0','other_route'),('e1000g0','other_route'),('','unknown')]:
            with patch('reach.command',return_value=(0,'  interface: '+value+'\n')) as tool:
                self.assertEqual(reach.route('8.8.8.8'),path)
                self.assertEqual(tool.call_args.args[0],['/usr/sbin/route','-n','get','8.8.8.8'])
    def test_resolver_deadline(self):
        for rc,result in ((124,None),(1,None),(126,''),(0,'8.8.8.8')):
            with patch('reach.command',return_value=(rc,'8.8.8.8\n')) as tool:
                self.assertEqual(reach.system(reach.WEB),result)
                self.assertIn('getaddrinfo',tool.call_args.args[0][3])
                self.assertLessEqual(tool.call_args.args[1],3)
    def test_route_generation(self):
        def key(gw='192.0.2.1',refs=5,other=''):
            return axio.decode('','','','default '+gw+' UG 3 %s iwx0'%refs+other,'disabled')['route_id']
        self.assertEqual(key(),key(refs=1234))
        self.assertNotEqual(key(),key(other='\n0.0.0.0/1 192.0.2.1 UG 0 0 tun0'))
        self.assertNotEqual(key(),key('192.0.2.4'))
    def test_late_across_same_prefix(self):
        for field in ('route_id','resolver_id','fw_faults','ack_id','epoch','offered_dns_id','dns_id','started_ns'):
            s=live()
            w=reach.Watch(lambda:1)
            w.reset(reach.identity(s))
            w.out.put((w.ticket,dict(probe='internet'),0))
            with patch('reach.threading.Thread.start'):
                w.tick(dict(s,**{field:55}),True,Mock())
                self.assertEqual(w.status,'checking')
                self.assertIsNone(w.last)

if __name__=='__main__':
    unittest.main(verbosity=2)
