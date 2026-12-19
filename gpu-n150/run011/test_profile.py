from pathlib import Path
import unittest
import profiles11 as p


class Profiles(unittest.TestCase):
    def setUp(self):
        self.items=set(p.NATIVE)|{p.DATA,p.XKB+'rules/evdev',p.XKB+'symbols/us',p.XKB+'symbols/ru'}
        self.abi={n:dict(current=12101025,kind=k,version=v,abi=p.c.ABI[k])
                  for n,(k,_,v) in p.module9.VERSIONS.items()}
        self.defaults={k:str(p.TARGET/v) for k,v in p.CONFIG.items()}
        self.env=p.environment(p.TARGET)

    def test_isolation(self):
        p.policy(self.items,self.env,self.defaults,self.abi)
        for item in ('virtual.conf','bin/client10','bin/xkbcomp.real','lib/joint9.so',
                     'lib/dri/swrast_dri.so','lib/xorg/modules/input/void_drv.so',
                     'lib/xorg/modules/drivers/dummy_drv.so','/usr/lib/libGL.so.1',p.XKB+'../bad'):
            with self.assertRaises(ValueError):p.policy(self.items|{item},self.env,self.defaults,self.abi)

    def test_abi(self):
        for name in self.abi:
            bad={**self.abi,name:dict(self.abi[name],abi=[23,0])}
            with self.assertRaises(ValueError):p.policy(self.items,self.env,self.defaults,bad)

    def test_environment(self):
        for k,v in [('LD_LIBRARY_PATH','/usr/lib'),('GALLIUM_DRIVER','softpipe'),
                    ('LIBGL_ALWAYS_SOFTWARE','1'),('LIBGL_DRIVERS_PATH','/usr/lib/dri')]:
            with self.assertRaises(ValueError):p.policy(self.items,dict(self.env,**{k:v}),self.defaults,self.abi)
        for k in self.defaults:
            bad={**self.defaults,k:str(p.relocate.MOVED/p.CONFIG[k])}
            with self.assertRaises(ValueError):p.policy(self.items,self.env,bad,self.abi)

    def test_system_escape(self):
        name='bin/Xorg'
        row=dict(elf='ELFCLASS64 ELFDATA2LSB EM_AMD64',
                 dynamic='] RUNPATH 0 '+p.relocate.runpath(name)+'\n] NEEDED 0 libGL.so.1',
                 ldd=dict(rc=0,text='libGL.so.1 => '+str(p.TARGET/'lib/libGL.so.1')))
        p.dependencies(name,row,p.TARGET)
        for leak in ('libGL.so.1 => /usr/lib/64/libGL.so.1','libGL.so.1 => (file not found)'):
            row['ldd']['text']=leak
            with self.assertRaises(ValueError):p.dependencies(name,row,p.TARGET)

    def test_relocation(self):
        import subprocess,tempfile,paths11
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'control.so'
            src=b'const char path[]="'+paths11.OLD+b'/etc/libva.conf";\n'
            src+=b'const char header[]="header'+paths11.NEW+b'/test.h";\n'
            subprocess.run(['gcc','-fPIC','-shared','-xc','-','-o',f],input=src,check=True)
            data=f.read_bytes()
            row=paths11.apply(f)
            self.assertEqual(len(row['changes']),1)
            raw=f.read_bytes()
            self.assertEqual(data.replace(paths11.OLD,paths11.NEW),raw)
            paths11.verify(raw,row)
            with self.assertRaises(ValueError):paths11.verify(data,row)
            with self.assertRaises(ValueError):paths11.verify(raw,dict(row,changes=[]))
            with self.assertRaises(ValueError):paths11.verify(raw.replace(b'.conf',b'.test'),row)
            with self.assertRaises(ValueError):paths11.verify(raw,dict(row,changes=[[0,'.text']]))
