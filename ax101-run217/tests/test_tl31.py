"""Run with the real storage, desktop preferences, controller and synthetic radio."""
import json, tempfile, unittest
from unittest.mock import patch
from fixtures import Sim,ap,row,storage,manager
from test_rc2 import live

OLD=ap(71,'Mobile lab')
OTHER=ap(72,OLD[0])
NEW=ap(73,OLD[0])
def seen(n):
    return dict(row(n),psk=True)
def file(folder,n):
    return folder/(n[1].replace(':','-')+'.json')

class Migration(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s=s=Sim(tmp.name)
        self.p=p=s.p
        self.key=storage.derive(OLD,'test-value')
        self.other=storage.derive(OTHER,'test-alternative')
        p.save(OLD,self.key)
        p.save(OTHER,self.key)
        s.aps=[seen(NEW)]

    def owners(self):
        return self.p.owners(self.s.aps,self.p.all())

    def legacy(self,n):
        file(self.p.new,n).unlink()
        storage.write(file(self.p.old,n),json.dumps(dict(ssid=n[0],bssid=n[1],password='test-value')))

    def test_malformed_policy(self):
        path=self.p.new/(storage.profile_id(OTHER)+'.prefs')
        for raw in ('[1, 0]','[true, true]','[true, 10]','{}',''):
            storage.write(path,raw)
            self.assertEqual(self.s.c.settings.profile(OTHER),(False,0))
            self.assertFalse(self.owners())
            self.s.run('power_on')
            self.assertFalse(self.s.ops('wpa') or self.s.ops('open'))
            self.assertEqual(storage.read(path),raw)
        self.s.c.settings.profile(OTHER,(True,0))
        self.assertIn(tuple(NEW),self.owners())

    def test_repeated_resolve_no_persistent_binding(self):
        self.legacy(OTHER)
        original=self.p.all()
        self.s.run('power_off')
        self.s.new()
        self.s.aps=[seen(NEW)]
        self.s.run('power_on')
        self.assertEqual(self.s.ops('wpa'),[NEW])
        self.assertEqual(self.p.all(),original)
        self.s.run('power_off')
        self.s.new()
        self.s.aps=[seen(ap(73,NEW[0],'none'))]
        self.s.run('power_on')
        self.assertFalse(self.s.ops('open'))
        self.assertEqual(self.p.all(),original)

    def test_duplicates(self):
        self.s.run()
        self.assertEqual(self.s.ops('wpa'),[NEW])
        self.assertIn(self.owners().get(tuple(NEW)),(OLD,OTHER))
        self.assertNotIn(NEW[1],self.p.all())
        for data in (self.s.events,self.s.logs):
            self.assertFalse(any(k in str(data) for k in (self.key,self.other,'test-value')))

    def test_forget_must_not_roam_back(self):
        self.s.run('forget',OLD)
        self.s.new()
        self.s.aps=[seen(OLD)]
        self.s.run()
        self.assertFalse(self.s.muts())
        self.assertNotIn(tuple(OLD),self.owners())
        self.assertTrue(self.p.get(OTHER)==self.key)
        self.p.save(OLD,self.key)
        self.assertEqual(self.owners()[tuple(OLD)],OLD)

    def test_mixed_and_legacy_restart(self):
        for n in (OLD,OTHER):
            self.legacy(n)
            before=file(self.p.old,n).read_bytes()
            p=storage.Profiles(self.s.home)
            self.assertIn(tuple(NEW),p.owners(self.s.aps,p.all()))
            self.assertTrue(file(p.old,n).read_bytes()==before)
            self.assertFalse(file(p.new,n).exists())

    def test_three_addresses_two_bands_and_new_channel(self):
        self.p.save(ap(76,OLD[0]),self.key)
        for band in (2,5,2):
            self.s.aps=[dict(seen(ap(i,OLD[0])),band=band,channel=36 if band==5 else 6)
                        for i in range(90,112)]
            with patch.object(self.p,'get',wraps=self.p.get) as read:
                owners=self.owners()
            self.assertEqual(len(owners),22)
            self.assertEqual(len(set(n[1] for n in owners.values())),1)
            self.assertLessEqual(read.call_count,3)

    def test_distinct_credential(self):
        self.p.save(OTHER,self.other)
        self.assertFalse(self.owners())
        self.s.run()
        self.assertFalse(self.s.muts())

    def test_prohibited_duplicate(self):
        for n in (OLD,OTHER):
            self.s.c.settings.profile(n,(False,8))
        self.s.run()
        self.assertFalse(self.s.muts())
        self.assertIn(tuple(NEW),self.owners())
        self.s.run('join',NEW)
        self.assertEqual(self.s.ops('wpa'),[NEW])
        self.s.run('power_off')
        self.s.run('power_on')
        self.assertEqual(self.s.ops('wpa'),[NEW])

    def test_conflicting_policy(self):
        for v in ((True,8),(False,0),(False,9)):
            self.s.c.settings.profile(OLD,v)
            self.assertFalse(self.owners())
            self.s.run('power_on')
            self.assertFalse(self.s.ops('wpa'))
            self.assertFalse(self.s.ops('open'))

    def test_priority_and_no_rewrite(self):
        for n in (OLD,OTHER):
            self.s.c.settings.profile(n,(True,9))
        before={p.name:p.read_bytes() for p in self.p.new.glob('*.prefs')}
        self.s.aps.append(row(ap(2,'Studio'),'excellent'))
        self.s.run()
        self.assertEqual(self.s.ops('wpa'),[NEW])
        self.assertTrue(all((self.p.new/k).read_bytes()==v for k,v in before.items()))

    def test_conflicting_scan_row(self):
        self.s.aps.append(dict(seen(NEW),psk=False))
        self.assertFalse(self.owners())
        self.s.aps=[seen(NEW),seen(ap(72,'Another'))]
        self.assertFalse(self.owners())

    def test_corrupt_hidden_record(self):
        storage.write(file(self.p.new,OTHER),'{}')
        self.assertFalse(self.owners())
        self.s.run()
        self.assertFalse(self.s.muts())

    def test_bad_override(self):
        self.legacy(OTHER)
        storage.write(file(self.p.new,OTHER),json.dumps(dict(ssid=OTHER[0],bssid=OTHER[1],pmk='invalid')))
        self.assertNotIn(OTHER[1],self.p.all())
        with self.assertRaises(ValueError):
            self.p.get(OTHER)

    def test_legacy_shadow(self):
        self.legacy(OTHER)
        self.p.save(OTHER,self.other)
        self.assertFalse(self.owners())
        self.s.aps=[seen(OTHER)]
        self.assertEqual(self.owners()[tuple(OTHER)],OTHER)
        self.assertTrue(self.p.get(OTHER)==self.other)

    def test_incompatible_and_open(self):
        for n in (ap(73,NEW[0],'none'),ap(73,NEW[0],'wep'),ap(73,NEW[0],'unknown'),ap(73,NEW[0].lower())):
            self.s.aps=[seen(n)]
            self.s.run('power_on')
            self.assertFalse(self.owners())
        self.s.aps=[row(NEW)]
        self.assertFalse(self.owners())
        self.assertFalse(self.s.ops('open') or self.s.ops('wpa'))

    def test_rekey_only_one(self):
        self.p.save(OLD,self.other)
        self.assertFalse(self.owners())
        self.p.save(OTHER,self.other)
        self.assertIn(tuple(NEW),self.owners())
        self.p.forget(OLD)
        self.assertEqual(self.owners()[tuple(NEW)],OTHER)
        self.p.forget(OTHER)
        self.assertFalse(self.owners())

    def test_explicit_and_no_open_or_stale(self):
        self.p.save(OTHER,self.other)
        self.s.run('scan')
        info=self.s.events[-1][2]
        self.assertNotIn(tuple(NEW),info['owners'])
        self.assertEqual(info['choices'][tuple(NEW)],(OLD,OTHER))
        self.s.run('join_profile',NEW,ap(2,'Studio'))
        self.s.run('join_profile',ap(73,NEW[0],'none'),OTHER)
        self.s.tick(60)
        self.s.run('join_profile',NEW,OTHER)
        self.assertFalse(self.s.muts())
        self.s.run('scan')
        original=self.s.call
        results=[]
        def record(action,**kw):
            if action=='wpa':
                results.append(not kw['auto'] and kw['pmk']==self.other)
            return original(action,**kw)
        self.s.c.call=record
        self.s.run('join_profile',NEW,OTHER)
        self.assertEqual(results,[True])
        self.assertIsNone(self.s.c.selected_profile)
        self.assertFalse(self.owners())
        self.s.run('power_off')
        self.s.run('power_on')
        self.assertEqual(self.s.ops('wpa'),[NEW])

    def test_revoke_after_scan(self):
        self.p.save(OTHER,self.other)
        self.s.run('scan')
        self.p.forget(OTHER)
        self.s.run('join_profile',NEW,OTHER)
        self.assertFalse(self.s.muts())
        self.assertEqual(self.s.events[-1][0],'rescan')

    def test_policy_change_before_send(self):
        self.p.forget(OTHER)
        before=self.s.c.notify
        def emit(g,key,s,extra):
            if key=='joining':
                self.s.c.settings.profile(OLD,(False,0))
            before(g,key,s,extra)
        self.s.c.notify=emit
        self.s.run()
        self.assertFalse(self.s.muts())
        self.assertEqual(self.s.events[-1][0],'rescan')

    def test_key_change_before_send(self):
        self.p.forget(OTHER)
        before=self.s.c.notify
        def emit(g,key,s,extra):
            if key=='joining':
                self.p.save(OLD,self.other)
            before(g,key,s,extra)
        self.s.c.notify=emit
        self.s.run()
        self.assertFalse(self.s.muts())
        self.assertEqual(self.s.events[-1][0],'rescan')

    def test_selected_rekey_requires_port(self):
        self.s.s=live(None,epoch=1,ip=False,route=False)
        self.s.run('scan')
        def change(action,**kw):
            if action=='wpa':
                self.s.s=live(NEW,epoch=self.s.s['epoch']+1,port_valid=confirmed,
                    ip=False,route=False,lease='SELECTING')
                return dict(rc=0)
            return self.s.call(action,**kw)
        self.s.c.call=change
        for confirmed in (False,True):
            self.s.run('join_profile',NEW,OTHER,'test-alternative',True)
            self.assertTrue(self.p.get(OLD)==self.key)
            self.assertTrue(self.p.get(OTHER)==(self.other if confirmed else self.key))
            self.assertFalse(file(self.p.new,NEW).exists())
        self.assertFalse(self.owners())
        self.assertEqual(self.s.events[-1][0],'dhcp_timeout')

if __name__=='__main__':
    unittest.main()
