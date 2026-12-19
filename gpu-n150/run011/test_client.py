from pathlib import Path
import tempfile,unittest
from client11 import generate,pixels,verify


def transcript():
    out=['FOCUS RESIZE EXPOSE XTEST-POINTER PASS','PRESENT version=1.0']
    for n in range(1,9):
        p=3+n%2
        events=[f'IDLE {n} {p}',f'COMPLETE {n} {p} {n+100} {n}']
        if n%2:events.reverse()
        out.extend([f'SUBMIT {n} {p}',*events,f'RELEASE {n} {p} {n*0x010509:06x}'])
    return '\n'.join(out+list(pixels()))


class Desktop(unittest.TestCase):
    def test_insert(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'client.c'
            generate(f)
            self.assertIn('XGetImage magenta PASS',f.read_text())
            self.assertIn('present11(root)',f.read_text())

    def test_channels_flip_and_previous_frame(self):
        t=transcript()
        self.assertEqual(verify(t)['pixels'],10)
        for key,value in [('ff0000 ff0000','ff0000 0000ff'),('0 0 31 ff0000','0 0 0 ff0000'),
                          ('1 0 0 31 00ff00 00ff00','1 0 0 31 ff0000 ff0000')]:
            self.assertIn(key,t)
            with self.assertRaises(ValueError):verify(t.replace(key,value,1))

    def test_event_damage(self):
        t=transcript()
        for key,value in [('IDLE 1 4','IDLE 1 3'),('IDLE 1 4',''),('COMPLETE 8 3','COMPLETE 7 3'),
                          ('RELEASE 1','SUBMIT 1'),('108 8','108 2'),('SUBMIT 3 4','SUBMIT 3 5')]:
            self.assertIn(key,t)
            with self.assertRaises(ValueError):verify(t.replace(key,value,1))


class Mate(unittest.TestCase):
    def test_silent_ldd_failure(self):
        import desktop11 as m
        records={k:dict(rc=0,out='libX11.so.4 => /usr/lib/64/libX11.so.4') for k in m.APPS}
        m.readiness(records)
        for text in ('libtdb.so.1 => (file not found)','symbol not found: tdb_open','fatal: dconf'):
            records['mate-session']['out']=text
            with self.assertRaises(ValueError):m.readiness(records)


class Replay(unittest.TestCase):
    def test_present_controls(self):
        import controls11
        rejected=controls11.present(transcript())
        self.assertEqual(len(rejected),8)
        self.assertEqual(set(rejected.values()),{'ValueError'})


class Raster(unittest.TestCase):
    def test_strict_final_image(self):
        from client11 import raster
        log=[transcript()]
        for mode in (0,1):
            for line in pixels():
                _,n,x,y,gy,c,_=line.split()
                log.append(f'SCISSOR {mode} {n} {x} {gy} {c} {c} 0')
            log.append(f'SCISSOR_RESULT {mode} 0')
            log.append(f'GL_STATUS {mode} draw=0 read=0')
            log.append(f'FULL_RASTER {mode} pixels=1024 differences=0')
        t='\n'.join(log)
        self.assertEqual(raster(t)['raster'],2048)
        for before,after in [('differences=0','differences=1'),('read=0','read=1280'),
                             ('ff0000 ff0000','ff0000 0000ff'),('SCISSOR 1','SCISSOR 2'),
                             ('SCISSOR_RESULT 1 0','SCISSOR_RESULT 1 1')]:
            with self.assertRaises(ValueError):raster(t.replace(before,after,1))

class Notification(unittest.TestCase):
    def test_isolated_service(self):
        import desktop11 as m,ips11
        with tempfile.TemporaryDirectory() as d:
            usr=Path(d)/'usr'
            binary=usr/'libexec/mate/notification-area-applet'
            service=usr/'share/dbus-1/services/org.mate.panel.applet.NotificationAreaAppletFactory.service'
            for f in (binary,service):
                self.assertTrue(ips11.desktop_file(str(f.relative_to(d)),True))
                f.parent.mkdir(parents=True,exist_ok=True)
            self.assertEqual(m.notification(usr),'missing')
            binary.touch()
            service.write_text('Exec=/usr/bin/other\n')
            self.assertEqual(m.notification(usr),'unexpected service')
            service.write_text('Exec=/usr/libexec/mate/notification-area-applet --test\n')
            self.assertEqual(m.notification(usr),'private Exec')
            self.assertEqual(service.read_text(),'Exec='+str(binary)+' --test\n')

class ActualClient(unittest.TestCase):
    def test_scissor_before_pixels(self):
        import controls11
        for i in [1,2]:
            t=(Path(__file__).resolve().parents[1]/f'evidence/run011/N02-{i}-client.log').read_text()
            self.assertLess(t.index('SCISSOR 1 0 0 31 ff0000 ff0000'),t.index('PIXEL 0 0 0 31 ff0000 ff0000'))
            self.assertEqual(len(controls11.screen(t)),12)
            self.assertEqual(controls11.client11.raster(t)['scissor_mismatch'],[10,0])
            self.assertEqual(sum(l.startswith('SCISSOR 0 ') and l.endswith(' ff00ff 0')
                    for l in t.splitlines()),10)


class Diagnostic(unittest.TestCase):
    def test_n02_is_still_immediate_read_failure(self):
        from client11 import raster
        for i in (1,2):
            text=(Path(__file__).resolve().parents[1]/f'evidence/run011/N02-{i}-client.log').read_text()
            self.assertEqual(raster(text)['scissor_mismatch'],[10,0])
            self.assertIn('BUFFERS double=0 draw=1028 read=1028 error=0',text)
            rows=[s.split() for s in text.splitlines() if s.startswith('SCISSOR ')]
            self.assertTrue(all(r[-2:]==['ff00ff','0'] for r in rows[:10]))
            self.assertTrue(all(r[-2:]==[r[5],'0'] for r in rows[10:]))
