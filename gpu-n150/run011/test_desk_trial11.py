import json,unittest
import desk_trial11 as d


class DesktopInventory(unittest.TestCase):
    def test_require_manager_and_cleanup(self):
        before=['org.mate.Panel','org.mate.Caja','org.gnome.SessionManager']
        after=dict(session=0,window=0,tray=0,logout=0,before=None,caja=0,services=[])
        text='\n'.join(['BUS '+json.dumps(before),'EXIT '+json.dumps(after),
            'PANEL [":1.3", ":1.3"]','INPUT shift caps groups PASS','POINTER pressed=1 released=1',
            'EWMH wm=1 managed=1 focus=1 resized=1 exposed=1 tray=1 errors=0',
            'MOCK XEmbed manager=external requests=0 embedded=1 activation=1 popup=1'])
        self.assertTrue(d.process_log(text)['desktop'])
        for a,b in [('external','test'),('wm=1','wm=0'),('tray=1','tray=0'),('managed=1','managed=0'),
                    ('org.mate.Caja','other'),('[]','["org.mate.Panel"]'),('EXIT ','missing '),('errors=0','errors=01'),
                    ('":1.3"]','":1.4"]'),('INPUT ','? '),('released=1','released=0'),
                    ('"before":','"missing":'),('"session": 0','"session": false')]:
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

    def test_p04_source_loss_and_wrong_digest(self):
        import xinputs11 as src
        url,digest=src.pins()[src.SERVER]
        self.assertEqual(len(src.pins()),11)
        self.assertEqual(digest,'6ad4e3c7b59a309b32c92e5c15ce1267110f9e13f1ac78da62361a628da1a0eb')
        def unavailable(cmd):
            self.assertTrue(cmd[-1].startswith('https://'))
            raise src.sp.CalledProcessError(28 if cmd[-1]==url else 22,cmd)
        def mirror(cmd):
            if cmd[-1] in src.locations(url)[:2]:return unavailable(cmd)
            return b'fixture'
        log=[]
        self.assertEqual(src.acquire(url,src.hashlib.sha256(b'fixture').hexdigest(),log,mirror),b'fixture')
        self.assertEqual([r['error'] for r in log[:-1]],[28,22])
        with self.assertRaises(ValueError):src.acquire(url,digest,[],mirror)
        with self.assertRaises(ValueError):src.acquire(url,digest,[],unavailable)

    def test_p05_clean_runner_and_existing_tree(self):
        import io,tarfile,tempfile,xinputs11 as src
        from pathlib import Path
        from unittest.mock import patch
        def subtree(root,path,only):
            self.assertEqual(only,{'ninja','portx'})
            root.mkdir()
            path.write_text(json.dumps({k:dict(revision=src.x.inputs.stage.PINS[k]['sha'],
                tree=src.x.inputs.stage.TREES[k]) for k in only}))
        def archive(url,digest,log):
            log.append(dict(url=url,sha256=digest))
            name=next(k for k,v in src.pins().items() if v==(url,digest))
            raw=io.BytesIO()
            with tarfile.open(fileobj=raw,mode='w') as t:
                t.addfile(tarfile.TarInfo(name+'/fixture'))
            return raw.getvalue()
        with tempfile.TemporaryDirectory() as w, patch.object(src.x.inputs.stage,'stage',subtree), \
                patch.object(src.x.inputs,'verify_recipes') as recipes,patch.object(src,'acquire',archive), \
                patch.object(src.x,'rules',return_value={}):
            ev=Path(w)
            root=ev/'inputs/components'
            src.prepare(root,ev)
            recipes.assert_called_once_with(root,repo='portx')
            self.assertEqual(set(src.pins()),{p.name for p in root.iterdir()})
            with self.assertRaises(FileExistsError):src.prepare(root,ev)
            f=ev/'x11-downloads.json'
            data=src.read(f)
            data[src.SERVER][0]['sha256']='0'*64
            f.write_text(json.dumps(data))
            with self.assertRaises(ValueError):src.verify(ev)

    def test_guest_39_ips_integrity(self):
        import hashlib,tempfile
        from unittest.mock import patch
        from pathlib import Path
        with tempfile.TemporaryDirectory() as w,patch.object(hashlib,'file_digest',None,create=True):
            root=Path(w)
            items={}
            for i in range(155):
                b=b'a'*(1024*1024+15 if i==3 else i)
                name=str(i)
                (root/name).write_bytes(b)
                items[name]=dict(sha256=hashlib.sha256(b).hexdigest())
            d.check_payloads(root,items)
            (root/'154').write_bytes(b'changed')
            with self.assertRaises(ValueError):d.check_payloads(root,items)
            with self.assertRaises(ValueError):d.check_payloads(root,{})
