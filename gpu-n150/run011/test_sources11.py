"""Simulate every remote being down, corrupt, or the sole working mirror."""
import hashlib, json, subprocess, tempfile, unittest
from pathlib import Path
import xinputs11 as src
import front11


class InputIntegrity(unittest.TestCase):
    def test_exact_xkb_pin(self):
        url,digest=src.pins()['xkeyboard-config-2.44']
        self.assertEqual(digest,'54d2c33eeebb031d48fa590c543e54c9bcbd0f00386ebc6489b2f47a0da4342a')
        self.assertEqual(url,'https://www.x.org/releases/individual/data/xkeyboard-config/xkeyboard-config-2.44.tar.xz')
        self.assertGreater(len(src.locations(url)),5)

    def test_each_endpoint(self):
        for name,(url,pin) in src.pins().items():
            data=name.encode()
            sources=src.locations(url)
            self.assertEqual(len(set(sources)),len(sources))
            self.assertGreaterEqual(len(sources),3)
            def fetch(cmd):
                self.assertEqual(cmd[1:5],['--proto','=https','--proto-redir','=https'])
                self.assertTrue(cmd[-1].startswith('https://'))
                if cmd[-1]!=chosen:raise subprocess.CalledProcessError(22,cmd)
                return data
            for i,chosen in enumerate(sources):
                log=[]
                self.assertEqual(src.acquire(url,hashlib.sha256(data).hexdigest(),log,fetch),data)
                self.assertEqual([x['url'] for x in log],sources[:i+1])
                bad=[]
                with self.assertRaisesRegex(ValueError,'digest '):
                    src.acquire(url,pin,bad,fetch)
                self.assertEqual(log,bad)
            chosen=None
            log=[]
            with self.assertRaisesRegex(ValueError,'no source '):src.acquire(url,pin,log,fetch)
            self.assertEqual(log,[dict(url=k,error=22) for k in sources])

    def test_reject_incomplete_or_forged_records(self):
        with tempfile.TemporaryDirectory() as w:
            ev=Path(w)
            (ev/'component-sources.json').write_text(json.dumps({k:dict(revision=src.x.inputs.stage.PINS[k]['sha'],
                tree=src.x.inputs.stage.TREES[k]) for k in src.TREES}))
            data={n:[dict(url=u,sha256=h)] for n,(u,h) in src.pins().items()}
            def verify(rows):
                (ev/'x11-downloads.json').write_text(json.dumps(rows))
                src.verify(ev)
            verify(data)
            for k,(url,pin) in src.pins().items():
                chain=[dict(url=u,error=22) for u in src.locations(url)[:-1]]
                good=dict(url=src.locations(url)[-1],sha256=pin)
                verify({**data,k:chain+[good]})
                for broken in ([],[good],chain+[dict(good,error=22)],chain+[dict(good,sha256='0'*64)],
                               [dict(chain[0],error=True)]+chain[1:]+[good],chain+[good,good]):
                    with self.assertRaises(ValueError):verify({**data,k:broken})
                with self.assertRaises(ValueError):verify({n:v for n,v in data.items() if n!=k})

    def test_original_map(self):
        self.assertEqual(front11.exercise(),(front11.HERE.parent/'evidence/run011/front11.log').read_text())
        raw=(front11.HERE/'upstream/dri_sw_winsys.c').read_bytes()
        with self.assertRaisesRegex(ValueError,'winsys code'):front11.parts(raw+b' ')

    def test_compare_ips_sets(self):
        import desktop_sources11 as s
        before=dict(manifests={},links={},files={str(i):{'sha256':str(i)} for i in range(130)})
        more={'mate/usr/share/caja/ui/'+str(i)+'.xml':{} for i in range(25)}
        after=dict(before,files={**before['files'],**more})
        self.assertEqual(len(s.compare(before,after)),25)
        for data in [dict(after,links={'a':'b'}),dict(after,manifests={'a':'b'}),
                     dict(after,files={**after['files'],'0':{}}),
                     dict(after,files={**after['files'],'usr/bin/other':{}})]:
            with self.assertRaises(ValueError):s.compare(before,data)
