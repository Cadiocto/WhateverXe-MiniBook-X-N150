"""A freshly acknowledged EXTEND need not restore the promised default."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from tl57_paths import scene,go,A,B,C,D,manager,priv,storage

def obstruct(b,mode='persistent'):
    real=b.run_os
    def run(cmd,sec):
        if cmd==[priv.IP,'refresh-addr','iwx0/v4']:
            if mode=='stale':
                b.steps.append('renew')
                return 0,''
            result=real(cmd,sec)
            if mode!='simple':b.break_route()
            return result
        return real(cmd,sec)
    b.run_os=run

class DefaultRoute(unittest.TestCase):
    def test_deferred_reacquisition(self):
        for mode in ('persistent','simple','stale'):
            with self.subTest(mode=mode),scene() as b:
                go(b)
                before=len(b.steps)
                obstruct(b,mode)
                b.break_route()
                b.settle(6)
                self.assertEqual(b.steps[before:].count('renew'),1)
                self.assertNotIn('drop',b.steps[before:])
                b.settle(40)
                self.assertEqual(manager.ready(b.sample()),mode!='stale',b.steps[before:])
                want=['renew']+(['ACK'] if mode!='stale' else [])
                if mode=='persistent':want+=['drop','cache','start','ACK']
                self.assertEqual(b.steps[before:],want)
                b.break_route()
                b.settle(140)
                self.assertEqual(b.steps[before:],want)
                self.assertEqual(b.ops('wpa'),[C])

    def test_first_bound_no_default(self):
        with scene() as b:
            old=b.reply
            def ack():
                old()
                if b.steps.count('ACK')==1:b.break_route()
            b.reply=ack
            obstruct(b)
            b.delay=.2
            b.run('join',C)
            b.settle(56)
            self.assertTrue(manager.ready(b.sample()),b.steps)
            self.assertEqual(b.steps,['drop','wpa','cache','start','ACK','renew','ACK','drop','cache','start','ACK'])

    def test_abandon_on_change(self):
        for fault in ('recovered','busy','manager','user','new-agent','other','revoke','generation','changed','restart','wrong'):
            with self.subTest(fault=fault),scene() as b:
                go(b)
                before=len(b.steps)
                obstruct(b)
                b.break_route()
                b.settle(6)
                self.assertEqual(b.steps[before:],['renew','ACK'])
                if fault=='recovered':b.s.update(gateway=b.s['address'].rsplit('.',1)[0]+'.1')
                if fault=='busy':b.s['client_busy']=True
                if fault=='user':b.p.manual(True)
                if fault=='new-agent':b.client='other'
                if fault=='manager':b.s['managed']=True
                if fault=='other':
                    old=b.now
                    b.now=lambda *a:dict(old(*a),other_default=True)
                if fault=='revoke':b.c.settings.profile(C,(False,0))
                if fault=='generation':b.s['epoch']+=1
                if fault=='changed':b.revision+=1
                if fault=='wrong':b.break_route(True)
                if fault=='restart':
                    b.c.close()
                    b.new()
                    b.c.boot='d'*12
                b.settle(80)
                self.assertEqual(b.steps[before:],['renew','ACK'])
                self.assertFalse(b.ops('radio_off') or b.ops('radio_on'))

if __name__=='__main__':unittest.main(verbosity=2)
