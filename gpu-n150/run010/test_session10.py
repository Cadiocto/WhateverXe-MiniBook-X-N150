from pathlib import Path
import tempfile,unittest,sys,json
import inspect10 as a
from session10 import check_tree, cookie, EXTRA, SESSION_FILES, RUNTIME, M
sys.path.insert(0,str(a.c.GPU/'ci'))
from request_input import read_request, RequestError


class SessionChecks(unittest.TestCase):
    def test_request(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'request.json'
            row=dict(stage='R10-X03',scope='SESSION',reason='Xorg')
            f.write_text(json.dumps(row))
            self.assertEqual(read_request(f),row)
            for updates in [dict(scope='TABLES'),dict(stage='R9-U05'),dict(stage='R10-X99'),
                            dict(reason=''),dict(scope='UNIFIED'),dict(optional=1)]:
                f.write_text(json.dumps({**row,**updates}))
                with self.assertRaises(RequestError): read_request(f)

    def test_foreign(self):
        base=['lib/libGL.so.1','lib/dri/swrast_dri.so']
        raw='10: client\n'+'\n'.join(str(M/n) for n in base)+'\n/lib/64/libc.so.1\n'
        self.assertEqual(len(a.loaded(raw,base)['private']),2)
        for name in ('/usr/lib/64/libGL.so.1','/usr/lib/xorg/modules/input/foo.so',
                     '/tmp/libX11.so.4','/lib/64/iris_dri.so','/usr/lib/64/libdrm.so.2'):
            with self.assertRaises(ValueError): a.loaded(raw+name,base)
        with self.assertRaises(ValueError): a.loaded(raw,base+['lib/libEGL.so.1'])

    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in RUNTIME+EXTRA+SESSION_FILES:
                f=root/name
                f.parent.mkdir(exist_ok=True,parents=True)
                f.write_bytes(b'1')
            (root/'var/xkb').mkdir(parents=True)
            check_tree(root)
            for name in RUNTIME+EXTRA+SESSION_FILES:
                f=root/name
                f.unlink()
                with self.assertRaisesRegex(ValueError,'PRIVATE_MISSING '+name): check_tree(root)
                f.write_bytes(b'1')

    def test_no_shared_auth(self):
        self.assertNotEqual(cookie(),cookie())
        self.assertTrue(cookie().startswith(b'\xff\xff\x00\x00\x00\x03910'))

    def test_client(self):
        lines=['SERVER 12101025 uid=97','XKB AC01 groups=2 types=42 interpretations=122',
               'INPUT shift caps groups PASS','RULES evdev pc105 us,ru grp:alt_shift_toggle',
               *['EXT '+n+' 1' for n in 'GLX Present Composite RANDR XKEYBOARD XTEST'.split()],
               'EXT DRI3 0',
               *['KEY code=38 state=0x0 group='+g+' symbol='+k for g,k in
                 zip('000010','a A A a Cyrillic_ef a'.split())],
               'GLX version=1.4 server=1.4 vendor=SGI','RENDERER=softpipe direct=1','XGetImage magenta PASS','RGB 255 0 255 PASS','CLOSE PASS']
        raw='\n'.join(lines)+'\n'
        self.assertEqual(a.client(raw,97,legacy=True)['events'],6)
        with self.assertRaises(ValueError):a.client(raw,97)
        more=['XKB live map names compat PASS','ALT_SHIFT group=1 locked=1 mods=0x0','KEY code=38 state=0x2000 group=1 symbol=Cyrillic_ef',
              'KEY code=38 state=0x2001 group=1 symbol=Cyrillic_EF','ALT_SHIFT group=0 locked=0 mods=0x0',
              'KEY code=38 state=0x0 group=0 symbol=a']
        raw=raw.replace('GLX version','\n'.join(more)+'\nGLX version')
        self.assertEqual(a.client(raw,97)['events'],9)
        for word in ('live map','ALT_SHIFT','locked=1','mods=0x0','Cyrillic_EF'):
            with self.assertRaises(ValueError):a.client(raw.replace(word,'missing'),97)
        for before in ('Cyrillic_ef','groups PASS','symbol=A','uid=97','EXT GLX 1','softpipe','direct=1','XGetImage magenta PASS','CLOSE PASS'):
            with self.assertRaises((ValueError,KeyError)): a.client(raw.replace(before,'missing'),97)

    def test_uid(self):
        sample='56686:\te/r/suid=60001  e/r/sgid=60001\n'
        a.server10.credentials(sample,56686,60001)
        for pid,uid in [(56687,60001),(56686,0),(56686,60002)]:
            with self.assertRaises(ValueError): a.server10.credentials(sample,pid,uid)
        with self.assertRaises(ValueError):
            a.server10.credentials(sample.replace('suid=60001','suid=0'),56686,60001)

    def test_forced_us(self):
        raw=b'evdev pc+us+ru:2+inet(evdev)+group(alt_shift_toggle) English (US) Russian'+bytes(12000)
        a.server10.keyboard(raw)
        for word in [b'ru:2',b'evdev',b'English (US)',b'Russian',b'group(alt_shift_toggle)']:
            with self.assertRaises(ValueError): a.server10.keyboard(raw.replace(word,b''))
        with self.assertRaises(ValueError): a.server10.keyboard(raw[:100])

    def test_module_path(self):
        import session10
        folder=M/'lib/xorg/modules'
        args=session10.arguments(17)
        self.assertEqual(args[-2:],['-modulepath',str(folder)])
        names=['extensions/libglx.so','libglamoregl.so','drivers/dummy_drv.so','input/void_drv.so']
        raw='ModulePath set to "'+str(folder)+'"\nABI class: X.Org ANSI C Emulation, version 0.4\n'
        raw+=''.join('(II) Loading '+str(folder/n)+'\n' for n in names)
        a.server10.module_path(raw,folder)
        old=raw.replace('modules"','modules,/usr/X11/lib/modules/"')
        a.server10.module_path(old,folder,legacy=True)
        for bad in (old,raw+raw,raw.replace('drivers/dummy','input/void'),raw.replace('0.4','0.3'),
                    raw+'(II) Loading /usr/X11/lib/modules/extensions/libglx.so\n'):
            with self.assertRaises(ValueError): a.server10.module_path(bad,folder)

    def test_local_socket(self):
        raw='sockname: AF_UNIX /tmp/.X11-unix/X910\n/devices/pseudo/poll@0:poll\n'
        a.server10.local_descriptors(raw)
        for bad in ('',raw+raw,raw.replace('X910','X0'),raw+'AF_INET6',raw+'/devices/pci@0',
                    raw+'/dev/dri/card0',raw+'/dev/fb'):
            with self.assertRaises(ValueError): a.server10.local_descriptors(bad)

    def test_controls(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/'steps.tsv'
            steps='installed-tools\t0\nstack-build\t0\npackages-unchanged\t0\n'
            (root/'hosted.tsv').write_text('stack-controls\t0\n')
            p.write_text(steps)
            a.server10.ledger(root)
            for raw in [steps+steps,'stack-build\t1\n'+steps,steps+'ignored\n',steps[:-2]]:
                p.write_text(raw)
                with self.assertRaises(ValueError): a.server10.ledger(root)

    def test_hosted(self):
        log=''.join(('test_case (Suite) ... ok\n'*n)+'Ran %d tests in 0.1s\n\nOK\n'%n
                    for n in (9,3,15,14,7,5,3,4,3,3,47))
        log+='-fsanitize=address,undefined -fno-sanitize-recover=all\n'
        log+='bounded C parser, truncations rejected 1582, individual bit flips 12656, refusals 1856\n'
        self.assertEqual(a.server10.hosted(log),113)
        for raw in [log.replace('47 tests','46 tests'),log.replace('ok','skipped',1),log[:-11],
                    log+'runtime error:',log+'LeakSanitizer',log.replace('1582','1581')]:
            with self.assertRaises(ValueError): a.server10.hosted(raw)

    def test_x02_recompile(self):
        verify=a.server10.active_map
        raw=bytes(13120)
        verify(raw,raw,1,'XKB: Reusing cached keymap')
        for n in (0,2,3):
            with self.assertRaisesRegex(ValueError,'recompilation'):verify(raw,raw,n,'')
        for msg in ("Couldn't compile keymap","Error compiling keymap"):
            with self.assertRaisesRegex(ValueError,'recompilation'):verify(raw,raw,1,msg)
        for pos in (0,32,len(raw)-1):
            other=raw[:pos]+bytes([1])+raw[pos+1:]
            with self.assertRaisesRegex(ValueError,'standalone'):verify(other,raw,1,'')

    def test_live_reader(self):
        src=(a.b.HERE/'client10.c').read_text()
        self.assertNotIn('XkbGetKeyboard(',src)
        for call in ('XkbGetMap','XkbGetNames','XkbGetCompatMap','XkbLockGroup','XTestFakeKeyEvent'):
            self.assertIn(call+'(',src)
