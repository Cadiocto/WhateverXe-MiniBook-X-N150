import subprocess,tempfile,unittest
from pathlib import Path
import ddx11 as d


class Inputs(unittest.TestCase):
    def test_dynsym(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)/'fixture.so'
            code=b'extern void expected(void); void entry(void){expected();} char mouseModuleData[24];'
            subprocess.run(['gcc','-fPIC','-shared','-xc','-','-o',path],input=code,check=True)
            data=path.read_bytes()
            row=d.symbols(data)
            self.assertEqual(row['exports']['mouseModuleData'],[1,24])
            self.assertIn('expected',row['strong'])
            for b in (data[:63],data[:-20],b'x'+data[1:]):
                with self.assertRaises(ValueError):d.symbols(b)

    def test_incomplete_binding(self):
        for name in ('mouse','kbd'):
            uses=['xf86AddInputDriver','xf86Msg']+(['xf86PostMotionEvent','xf86PostButtonEvent']
                    if name=='mouse' else ['xf86PostKeyboardEvent'])
            driver=dict(exports={name+'ModuleData':[1,24]},strong=dict.fromkeys(uses+['di_init'],[0,0]),weak={})
            server=dict(exports=dict.fromkeys(uses,[2,42]))
            args=[name+'_drv.so',driver,server,{'libdevinfo.so.1'}]
            row=d.compare(*args)
            self.assertEqual(row['other_required'],['di_init'])
            with self.assertRaises(ValueError):d.compare(*args[:3],set())
            for key in uses:
                saved=server['exports'].pop(key)
                with self.assertRaises(ValueError):d.compare(*args)
                server['exports'][key]=saved
            driver['strong']['xf86Msg']=[1,0]
            with self.assertRaises(ValueError):d.compare(*args)
