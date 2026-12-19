import json,unittest
import desk_trial11 as d


class DesktopInventory(unittest.TestCase):
    def test_require_manager_and_cleanup(self):
        before=['org.mate.Panel','org.mate.Caja','org.gnome.SessionManager']
        after=dict(session=0,window=0,tray=0,logout=0,before=None,caja=0,services=[])
        text='\n'.join(['BUS '+json.dumps(before),'EXIT '+json.dumps(after),
            'EWMH wm=1 managed=1 focus=1 resized=1 exposed=1 tray=1 errors=0',
            'MOCK XEmbed manager=external requests=0 embedded=1 activation=1 popup=1'])
        self.assertTrue(d.process_log(text)['desktop'])
        for a,b in [('external','test'),('wm=1','wm=0'),('tray=1','tray=0'),('managed=1','managed=0'),
                    ('org.mate.Caja','other'),('[]','["org.mate.Panel"]'),('EXIT ','missing ')]:
            self.assertFalse(d.process_log(text.replace(a,b))['desktop'])
        for k in ('CRITICAL','Unable to load ui file','Could not find a theme','Cant find the layout file'):
            self.assertFalse(d.process_log(text+'\n'+k)['desktop'])

    def test_system_coverage(self):
        names={k:set() for k in d.LIBS}
        for v in d.PROBES.values():names[d.LIBS[0]].update(v['other_required'])
        self.assertTrue(all(not r['absent'] for r in d.resolve(names).values()))
        names[d.LIBS[0]].remove('di_init')
        self.assertEqual(d.resolve(names)['mouse_drv.so']['absent'],['di_init'])

    def test_assets_and_historical_failure(self):
        for k in ('themes/Raleigh/metacity-1/metacity-theme-1.xml','caja/ui/caja-shell-ui.xml','caja/caja.css'):
            self.assertTrue(d.ips11.resources('usr/share/'+k))
        for k in ('caja/ui/tool.sh','caja/ui/a/b.xml','themes/other/foo','tmp/caja/caja.css'):
            self.assertFalse(d.ips11.resources('usr/share/'+k))
        for i in [1,2]:
            fail=d.process_log((d.GPU/f'evidence/run011/N02-{i}-mate.log').read_text())
            self.assertFalse(fail['desktop'] or fail['real_tray'])
            self.assertIn('Could not find a theme',fail['problems'])
            self.assertIn('Cant find the layout file',fail['problems'])
