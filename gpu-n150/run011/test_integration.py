import csv,unittest,tempfile
from pathlib import Path
import integration11 as b


class Integration(unittest.TestCase):
    def test_hal(self):
        r=b.SOURCES['pad-rule']['match']
        pad=('tp_iichid',r['solaris.devfs_path'],'/dev/chuwipad')
        self.assertEqual(b.validate_hal(r,[pad,('usb','other','simulated')]),2)
        for x in ([],[pad,pad],[('usb',*pad[1:])],[(pad[0],'wrong',pad[2])]):
            with self.assertRaises(ValueError):b.validate_hal(r,x)
        with self.assertRaises(ValueError):b.validate_hal(r,[pad],[pad])
        for k in ('RelToAbs','Protocol','Emulate3Buttons','Buttons'):
            with self.assertRaises(ValueError):
                b.validate_hal({**r,'input.x11_options.'+k:'bad'},[pad])

    def test_launcher(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve()
            p=h/b.AUTO
            p.parent.mkdir(parents=True)
            for hidden in [True,False]:
                p.write_bytes(b.entry(hidden))
                p.chmod(0o600)
                self.assertEqual(b.launcher(h),not hidden)
            p.write_bytes(b.entry(False).replace(b'--autostart',b'--show'))
            with self.assertRaises(ValueError):b.launcher(h)
            p.write_bytes(b.entry(False))
            p.chmod(0o666)
            with self.assertRaises(ValueError):b.launcher(h)

    def test_timeline(self):
        h=b.sample()
        self.assertEqual((h['boots'],h['logins'],h['diagnostics']),(2,3,2))
        r=h['observations']
        first=[next(e for e in r if e['session']==i) for i in [1,2,3]]
        self.assertEqual([e['connected'] for e in first],[False,True,False])
        self.assertEqual([e['boot'] for e in first],[1,1,2])
        self.assertTrue(r[-1]['connected'])
        self.assertEqual(r[-1]['epoch'],16)
        self.assertEqual({e['profile'] for e in r if e['connected']},{'two','five','mobile'})

    def test_stale(self):
        k={'a':dict(allowed=True),'open':dict(allowed=False)}
        start=[('boot',None),('login',None)]
        for seq in [[('join','open')],[('login',None)],[('off',None),('join','a')],
                    [('join','a'),('association',2),('loss',None),('lease',2)],
                    [('join','a'),('association',2),('join','a'),('lease',2)],
                    [('join','a'),('traffic',2)],[('logout',None),('login',None),('icon',1)]]:
            with self.assertRaises(ValueError):b.grade(start+seq,k)

    def test_matrix(self):
        with (b.HERE.parent/'docs/RUN011-CHECKS.csv').open() as f:rows=list(csv.reader(f))[1:]
        self.assertEqual(len(rows),21)
        for i,row in enumerate(rows,1):
            self.assertTrue(row[0].endswith('-%02d'%i))
            self.assertTrue(all(row) and len(row)==8)
            self.assertEqual(row[4:7],['NOT TESTED']*3)

    def test_ui_source_drift(self):
        import tray_contract11 as ui
        with tempfile.TemporaryDirectory() as w:
            d=Path(w)
            for name in ui.PINS:
                (d/(name+'.py.txt')).write_text('raise RuntimeError("must not execute")')
                with self.assertRaises(ValueError):ui.functions(d,name,['dummy'])
