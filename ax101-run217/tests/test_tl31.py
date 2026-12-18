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

if __name__=='__main__':
    unittest.main()
