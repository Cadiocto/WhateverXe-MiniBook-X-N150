"""Offline checks for the disposable return lab."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import return_vm as vm


class Disk(unittest.TestCase):
    def test_watch_during_prior_ocr(self):
        import threading
        class Guest:
            def poll(self):
                return None

        def trial(before='ordinary',second='prompt',watch=True):
            release=threading.Event()
            qmp_thread=threading.get_ident()
            seen={'kernel','os'}
            data={'mode':'cold','single_overlay':True}
            captures=[]
            def command(proc,cmd,**args):
                self.assertEqual(threading.get_ident(),qmp_thread)
                if cmd=='query-status':
                    return {'running':True,'status':'running'}
                self.assertEqual(cmd,'screendump')
                path=Path(args['filename'])
                captures.append(path.name)
                path.write_text([before,'prompt',second][len(captures)-1])
                if len(captures)==3:
                    release.set()

            def read(path,*args):
                tag=Path(path).read_text()
                if tag==before and watch:
                    # An earlier OCR can finish after a new PS1 has gone.
                    self.assertTrue(release.wait(4))
                    self.assertEqual(Path(path).read_text(),before)
                return 'panic: stopped' if tag=='panic' else 'ordinary'

            with tempfile.TemporaryDirectory() as td, \
                    patch.object(vm,'qmp',side_effect=command), \
                    patch.object(vm,'ocr',side_effect=read), \
                    patch.object(vm,'magnify',return_value=b'frame'), \
                    patch.object(vm.console_pixels,'match',
                                 side_effect=lambda p:Path(p).read_text()=='prompt'):
                ok=vm.sample_screen(Guest(),Path(td),data,seen,vm.time.monotonic()+10,watch=watch)
            if watch:
                self.assertEqual(captures,['visible.ppm','probe.ppm','probe.ppm'])
            if ok and vm.goal('cold',seen):
                self.assertEqual(data.get('watch_frames'),1)
                self.assertEqual(data.get('watch_pairs'),1)
                self.assertEqual(data.get('raster_pairs'),1)
                self.assertEqual(data.get('session_frames'),2)
                self.assertTrue(data['confirmed_pre_ocr_pair'])
                return True
            return False
        self.assertFalse(trial(watch=False))
        self.assertTrue(trial())
        self.assertFalse(trial(second='cursor'))
        self.assertFalse(trial(before='panic'))

    def test_pre_ocr_pair(self):
        class Guest:
            def poll(self):
                return None

        def trial(second='prompt',pause=0,deadline=12,quick=True):
            ticks=[0.0]
            captures=[]
            captures_at_ocr=[]
            status=[]
            state={'mode':'cold','single_overlay':True}
            seen={'kernel','os'}
            def advance(seconds):
                ticks[0]+=seconds+.001
            def command(proc,cmd,**args):
                if cmd=='query-status':
                    status.append(ticks[0])
                    ok=len(status)!=pause
                    return {'running':ok,'status':'running' if ok else 'paused'}
                self.assertEqual(cmd,'screendump')
                path=Path(args['filename'])
                captures.append(ticks[0])
                self.assertFalse(path.exists())
                content='prompt' if len(captures)==1 else second
                if ticks[0]>=2:
                    content='cursor'
                if content!='missing':
                    path.write_text(content)
            def exact(p):
                return Path(p).read_text() in ('prompt','panic','error','timeout','greeter')
            def read(p,*args):
                captures_at_ocr.append(len(captures))
                advance(1.4)
                boot='OpenIndiana\nSunOS Release 5.11\nLast login: past\n'
                value=Path(p).read_text()
                if value=='timeout':
                    return None
                if value in ('prompt','cursor'):
                    # The exact raster is positive only for a prompt.
                    return boot+'unknown'
                return boot+{'error':'fatal error','panic':'panic: stopped',
                             'greeter':'oi console login:',
                             'history':'root@openindiana:~#'}[value]
            with tempfile.TemporaryDirectory() as td, \
                    patch.object(vm,'qmp',side_effect=command), \
                    patch.object(vm,'ocr',side_effect=read), \
                    patch.object(vm,'magnify',return_value=b'frame'), \
                    patch.object(vm.console_pixels,'match',side_effect=exact), \
                    patch.object(vm.time,'monotonic',side_effect=lambda:ticks[0]), \
                    patch.object(vm.time,'sleep',side_effect=advance):
                d=Path(td)
                proc=Guest()
                if quick:
                    (d/'visible.ppm').write_text('stale')
                    ok=vm.sample_screen(proc,d,state,seen,deadline)
                else:
                    # Reproduce the two sequential OCR operations in #11.
                    ok=True
                    for _ in range(2):
                        p=d/'visible.ppm'
                        p.unlink(missing_ok=True)
                        command(proc,'screendump',filename=str(p))
                        seen.update(vm.screen_markers(p,state,True))
                        vm.check_first_frame(proc,state)
                        advance(.45)
            accepted=ok and vm.goal('cold',seen)
            if accepted:
                self.assertEqual(len(captures),2)
                self.assertEqual(captures_at_ocr,[2]*4)
                self.assertEqual(state.get('live_first_frames'),1)
                self.assertTrue(state['confirmed_pre_ocr_pair'])
                self.assertEqual(state['last_pair_ms'],451)
                self.assertEqual(state['raster_pairs'],1)
                self.assertEqual(state['session_frames'],2)
            return accepted

        self.assertFalse(trial(quick=False))
        self.assertTrue(trial())
        for second in ('missing','cursor','panic','error','timeout','greeter','history'):
            with self.subTest(second=second):
                self.assertFalse(trial(second))
        for pause in range(1,5):
            self.assertFalse(trial(pause=pause))
        for deadline in (.4,.451,1,5):
            self.assertFalse(trial(deadline=deadline))

    def test_short_prompt_window(self):
        class Guest:
            def poll(self):
                return None
        guest=Guest()
        live={'running':True,'status':'running'}
        boot='OpenIndiana\nSunOS Release 5.11\nLast login: previous\n'
        prompt=boot+'root@openindiana:~#'
        # The first full prompt arrives just before an old poll. The second
        # can only be seen by taking a separate screenshot before the cursor.
        def observe(fast, paused=False):
            seen={'kernel','os'}
            data={'mode':'cold','single_overlay':True}
            first=now=24
            samples=0
            while now<32:
                current=prompt if now<26 else boot+'_'
                with patch.object(vm,'ocr',return_value=current), \
                        patch.object(vm,'magnify',return_value=b'frame'), \
                        patch.object(vm,'qmp',return_value=(
                            {'running':False,'status':'paused'} if paused else live)):
                    found=vm.screen_markers('image',data,True)
                    vm.check_first_frame(guest,data)
                samples+=1
                if vm.goal('cold',seen|found):
                    self.assertGreater(now,first)
                    self.assertEqual(samples,2)
                    self.assertEqual(data.get('live_first_frames'),1)
                    return True
                now+=vm.sample_delay('cold',seen,now,data.get('session_frames',0)) if fast else 5
            return False
        self.assertFalse(observe(False))
        self.assertTrue(observe(True))
        self.assertFalse(observe(True,True))
        self.assertLess(vm.sample_delay('cold',{'os','kernel'},99,1),1)
        self.assertEqual(vm.sample_delay('cold',{'os','kernel'},99,0),5)
        self.assertEqual(vm.sample_delay('after-kernel',{'os','kernel'},22,1),5)

    def test_width14_is_never_a_prompt(self):
        boot='OpenIndiana\nSunOS Release 5.11\nLast login: previous\n'
        prompt=boot+'root@openindiana:~#'
        data={'mode':'cold','single_overlay':True}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'frame.ppm'
            bg,fg=b'\0'*3,b'\xff'*3
            # One rectangular cell on a separate row below older output.
            p.write_bytes(b'P6\n640 72\n255\n'+bg*640*5+(fg*610+bg*30)*23+
                          bg*640+(fg*14+bg*626)*28+bg*640*15)
            with patch.object(vm,'ocr',return_value=prompt):
                self.assertFalse(vm.goal('cold',vm.screen_markers(p,data,True)))
            with patch.object(vm,'ocr',return_value=prompt+'\n_'):
                for _ in range(20):
                    self.assertFalse(vm.goal('cold',vm.screen_markers(p,data,True)))
                    self.assertNotIn('session_frames',data)
            self.assertEqual(data['screen']['stripe-cause-width'],20)
            self.assertEqual(data['stripe_last_unavailable']['width'],14)
            self.assertEqual(data['stripe_last_unavailable']['height'],28)

    def test_control_diagnostics(self):
        class Guest:
            def __init__(self,result):
                self.result=result
            def poll(self):
                return self.result
        for exitcode,active in [(None,True),(None,False),(1,False)]:
            data={'ok':False,'screen':{'stripe-cause-height':2,'stripe-unavailable':2}}
            rows=[bytes(7)]*2+[b'\0\x01\0\0\x01\0\0']*4+[bytes(7)]*3+[b'\x01'+bytes(6)]
            status={'running':active,'status':'running' if active else 'paused'}
            guest=Guest(exitcode)
            with patch.object(vm,'qmp',return_value=status) as query, \
                    patch.object(vm.console_pixels,'raster',return_value=rows):
                vm.rejected_control(guest,'unused',data)
                self.assertIs(data['running'],active)
                self.assertFalse(data['ok'])
                if exitcode is None:
                    query.assert_called_once_with(guest,'query-status')
                else:
                    query.assert_not_called()
                self.assertEqual(data['last_geometry'],{'width':7,'height':10,'bands':[
                    {'gap':0,'height':1,'width':1},{'gap':3,'height':4,'width':4}]})
                data['screen']['stripe-unavailable']+=1
                with self.assertRaises(ValueError):
                    vm.rejected_control(guest,'unused',data)

    def test_stripe_causes_are_diagnostic_only(self):
        def frame(width,height):
            bg,fg=b'\x01\x01\x11', b'\x01\x01\x12'
            row=fg*width+bg*(512-width)
            return b'P6\n512 80\n255\n'+row*height+bg*(512*(80-height))

        def result(status,output=b''):
            return vm.sp.CompletedProcess([],status,output,b'private-message')

        text='OpenIndiana\nSunOS Release 5.11\nLast login: private-name\n?'
        cases=[
            ('read',None,None), ('header',b'P5',None),
            ('geometry-or-size',frame(80,6)[:-1],None),
            ('foreground-majority',b'P6\n2 1\n255\n'+bytes(range(6)),None),
            ('blank',frame(0,0),None),
            ('height',frame(80,5),None), ('height',frame(80,33),None),
            ('width',frame(79,6),None), ('width',frame(481,6),None),
            ('ocr-empty',frame(80,6),result(0)),
            ('ocr-failed',frame(480,32),result(1,b'private-message')),
            ('ocr-timeout',frame(128,12),vm.sp.TimeoutExpired('ocr',4))]
        data={'screen':{},'mode':'cold','single_overlay':True}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'frame.ppm'
            for i,(reason,pixels,output) in enumerate(cases,1):
                with self.subTest(reason=reason):
                    if pixels is not None:
                        p.write_bytes(pixels)
                    found={'kernel','os'}
                    with patch.object(vm.sp,'run',side_effect=[output]) as proc:
                        vm.observe_session(data,found,1,text,text,p)
                    self.assertEqual(proc.call_count,int(output is not None))
                    self.assertEqual(found,{'kernel','os'})
                    self.assertFalse(vm.goal('cold',found))
                    self.assertNotIn('session_frames',data)
                    self.assertEqual(data['stripe_last_unavailable']['reason'],reason)
                    self.assertNotIn('private-',str(data))
                    counts=data['screen']
                    self.assertEqual(counts['stripe-unavailable'],i)
                    self.assertEqual(sum(v for k,v in counts.items()
                                         if k.startswith('stripe-cause-')),i)
        self.assertEqual(data['stripe_last_unavailable'],{
            'reason':'ocr-timeout','height':12,'width':128,'background_permille':962})

    def test_color_console(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'frame.ppm'
            bg,fg=b'\x08\x08\x11',b'\x08\x08\x23'
            header=b'P6\n200 36\n255\n'
            row=bg*40+fg*105+bg*55
            p.write_bytes(header+bg*4000+row*10+bg*1200)
            rows=vm.console_pixels.raster(p)
            self.assertEqual(sum(r.count(1) for r in rows),1050)
            self.assertIsNotNone(vm.console_pixels.bottom_row(rows))
            self.assertFalse(vm.console_pixels.match(p))
            # Even a single dim mark below the observed line is significant.
            p.write_bytes(p.read_bytes()[:-3]+fg)
            self.assertIsNone(vm.console_pixels.bottom_row(vm.console_pixels.raster(p)))
            self.assertFalse(vm.console_pixels.match(p))
        data={'mode':'cold','single_overlay':True}
        original='OpenIndiana\nSunOS Release 5.11\nLast login: Wed Dec 27\nunknown'
        with patch.object(vm,'ocr',side_effect=[original,original,'root@openindiana:~#']*2), \
                patch.object(vm,'magnify',return_value=b'frame'), \
                patch.object(vm.console_pixels,'bottom_row',return_value=b'stripe'):
            for _ in range(2):
                self.assertFalse(vm.goal('cold',vm.screen_markers('image',data,True)))
        self.assertEqual(data['screen']['stripe-shell'],2)
        self.assertNotIn('session_frames',data)

    def test_pixel_observation(self):
        boot='OpenIndiana\nSunOS Release 5.11\nLast login: previous\nprivate text'
        with patch.object(vm,'ocr',return_value=boot),patch.object(vm,'magnify',return_value=b'frame'), \
                patch.object(vm.console_pixels,'match',side_effect=[True,False,True,True]):
            state={'mode':'cold','single_overlay':True}
            for accepted in (False,False,False,True):
                self.assertEqual(vm.goal('cold',vm.screen_markers('image',state,True)),accepted)
            self.assertEqual(state['screen']['pixel-shell'],3)
            self.assertNotIn('private text',str(state))
            self.assertEqual(state['tail_classes'][0][-2:],['history','other'])
        with patch.object(vm,'ocr',return_value=boot+'\nfatal error'), \
                patch.object(vm,'magnify',return_value=b'frame'), \
                patch.object(vm.console_pixels,'match',return_value=True):
            self.assertFalse(vm.goal('cold',vm.screen_markers('image',state,True)))

    def test_passive_builder_terminal(self):
        boot='OpenIndiana\nSunOS Release 5.11\nLast login: Wed Dec 27\n'
        prompt=boot+'root@openindiana:~# _'
        state={'mode':'cold','single_overlay':True}
        with patch.object(vm,'ocr',return_value=prompt), patch.object(vm,'magnify',return_value=b'frame'):
            first=vm.screen_markers('image',state,True)
            self.assertFalse(vm.goal('cold',first))
            second=vm.screen_markers('image',state,True)
            self.assertIn('console-session',second)
            self.assertTrue(vm.goal('cold',second))
            self.assertFalse(vm.goal('after-kernel',second))
            self.assertNotIn('root@',str(state))
        for bad in (boot+'#',boot+'root@other:~#',prompt+' typed',prompt+'\npanic:',
                    prompt+'\nLast login:',boot+'root@openindiana:#',boot+'openindiana:~#'):
            with self.subTest(text=bad),patch.object(vm,'ocr',return_value=bad), \
                 patch.object(vm,'magnify',return_value=b'frame'):
                self.assertFalse(vm.goal('cold',vm.screen_markers('image',state,True)))
                self.assertNotIn('session_frames',state)

    def test_no_session_from_single_frame(self):
        prompt='Last login: test\nroot@openindiana:/root#'
        for state in (dict(mode='cold',single_overlay=True),dict(mode='after-kernel'),
                      dict(mode='cold',single_overlay=False)):
            with patch.object(vm,'magnify',return_value=b'frame'), \
                 patch.object(vm,'ocr',side_effect=[prompt,prompt,None,prompt,prompt]):
                for _ in range(3):
                    self.assertNotIn('console-session',vm.screen_markers('image',state,True))
        self.assertFalse(vm.goal('cold',{'os','console-session'}))
        self.assertFalse(vm.goal('cold',{'os','kernel','console-session','panic'}))

    def test_c893_login(self):
        boot = 'OpenIndiana\nSunOS Release 5.11\n'
        for tty in ('console', 'vt1', 'vt12'):
            prompt = boot+'oi-live.local '+tty+' login:'
            self.assertTrue(vm.goal('cold',vm.markers(prompt)))
            for cursor in ('_', ' █','▌'):
                self.assertNotIn('login',vm.markers(prompt+cursor))
                self.assertTrue(vm.goal('cold',vm.markers(prompt+cursor,True)))
        for row in ('Last console login:', 'oi terminal login:', 'oi vt login:',
                    'oi vt7 login: root', 'oi console login: __', 'oi console login: I',
                    'bad login:', 'oi vt2 login:\nnot ready', 'oi console login:\npanic:'):
            self.assertFalse(vm.goal('cold',vm.markers(boot+row,True)),row)

    def test_ppm_full_frame(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'frame.ppm'
            a,b,c,d=b'\n\xff\0',b'abc',b'xyz',b'\0\0\1'
            p.write_bytes(b'P6\n2 2\n255\n'+a+b+c+d)
            self.assertEqual(vm.magnify(p),b'P6\n4 4\n255\n'+(a+a+b+b)*2+(c+c+d+d)*2)
            for invalid in (b'P6\n1 1\n255\n', b'P5 1 1 255\nX', b'P6 9000 1 255\n'):
                p.write_bytes(invalid)
                self.assertIsNone(vm.magnify(p))

    def test_retry_ocr(self):
        prompt='host-name console login:'
        with patch.object(vm,'magnify',return_value=b'frame'):
            for first,second,expected in (
                    ('host-name console logln;',prompt,{'login'}),
                    ('oi','OpenIndiana\nSunOS Release 5.11\nlogin:',set()),
                    ('oi',prompt+'\npanic:',{'panic'}),
                    ('panic:',prompt,{'panic'}),
                    ('Last login:',prompt,set()),
                    (prompt+' typed',prompt,set()),
                    (prompt+'\nerror',prompt,set()),
                    ('oi',None,set()),
                    (None,prompt,set())):
                data={}
                with patch.object(vm,'ocr',side_effect=[first,second]):
                    self.assertEqual(vm.screen_markers('image',data,True),expected)
                self.assertNotIn('host-name',str(data))
                self.assertNotIn('typed',str(data))
            with patch.object(vm,'ocr',return_value='no login') as read:
                self.assertEqual(vm.screen_markers('image',{}),set())
                read.assert_called_once()

    def test_only_running_guest(self):
        self.assertTrue(vm.running({'running':True,'status':'running'}))
        for status in ('paused','shutdown','guest-panicked','io-error','prelaunch'):
            self.assertFalse(vm.running({'running':False,'status':status}))
        self.assertFalse(vm.running({'running':True,'status':'io-error'}))
        self.assertFalse(vm.running({'running':False,'status':'running'}))
        self.assertFalse(vm.running({}))

    def test_login_diagnostics(self):
        normal='Welcome to OpenIndiana\nSunOS Release 5.11\n'
        for line in ('Last login: Wed Dec 27','Failed login:', 'Previous login:',
                     'login: rejected', 'login: user', 'ext: login:'):
            with self.subTest(line=line):
                self.assertFalse(vm.goal('cold',vm.markers(normal+line)))
        for line in ('\x1b[0moi-live login: \r\n', 'login:', 'openindiana login :'):
            self.assertTrue(vm.goal('cold',vm.markers(normal+line)))
        for text in ('Welcome to OpenIndiana\nlogin:',
                     'OpenIndiana\nhostname: oi\nlogin:',
                     'OpenIndiana login:\nSunOS Release 5.11',
                     'OmniOS\nSunOS Release 5.11\nserver login:',
                     'Joyent\nSunOS Release 5.11\nlogin:',
                     normal+'login:\npanic: unable to boot',
                     normal+'login:\npanic (cpu 0)'):
            with self.subTest(text=text):
                self.assertFalse(vm.goal('cold',vm.markers(text)))
        self.assertFalse(vm.goal('after-kernel',vm.markers('SunOS Release 5.11')))
        self.assertFalse(vm.goal('at-loader',vm.markers('illumos loader')))

    def test_archived_observations(self):
        # Check only the recorded milestones. The old run saved neither the
        # raw OCR text nor the new query-status samples.
        path=Path(__file__).resolve().parents[1]/'preflight/evidence/return.json'
        runs=vm.json.loads(path.read_text())['runs']
        self.assertEqual(len(runs),8)
        for row in runs:
            if row['mode']!='early':
                self.assertTrue(vm.goal(row['mode'],set(row['observations'])),row['id'])

    def test_timeout_does_not_confirm_kernel(self):
        data={}
        with patch.object(vm.sp,'run',side_effect=vm.sp.TimeoutExpired('ocr',4)):
            missed=vm.screen_markers('image',data)
        self.assertEqual(missed,set())
        self.assertEqual(data,{'missing_frames':1})
        self.assertFalse(vm.goal('after-kernel',{'loader'}|missed))
        self.assertFalse(vm.goal('cold',{'os'}|missed))

    def test_isolation(self):
        for efi in (False,True):
            args=vm.vm_args(Path('/case-one'),efi)
            self.assertEqual(args[args.index('-nic')+1],'none')
            self.assertIn('accel=kvm',args[args.index('-machine')+1])
            self.assertIn('-no-reboot',args)
            self.assertIn('-S',args)
            self.assertEqual(args.count('-drive'),3 if efi else 1)
            self.assertNotIn(vm.IMAGE, ' '.join(args))
            self.assertNotIn('/dev/', ' '.join(args))
            self.assertNotIn('vfio', ' '.join(args))
            self.assertEqual(' '.join(args).count('/case-one/copy.qcow2'),1)
            self.assertEqual(' '.join(args).count('case-one/vars.fd'),int(efi))

    def test_partitions(self):
        data=bytearray(4096)
        self.assertFalse(vm.has_esp(data))
        data[512:520]=b'EFI PART'
        with self.assertRaises(ValueError):
            vm.has_esp(data)
        struct.pack_into('<QII',data,512+72,2,2,128)
        self.assertFalse(vm.has_esp(data))
        data[1152:1168]=vm.ESP
        self.assertTrue(vm.has_esp(data))
        struct.pack_into('<I',data,512+80,0xffffffff)
        with self.assertRaises(ValueError):
            vm.has_esp(data)

    def test_milestones(self):
        self.assertFalse(vm.goal('cold',vm.markers('login:')))
        a=vm.markers('\x1b[0mWelcome to OpenIndiana')
        self.assertTrue(vm.goal('at-loader',a))
        self.assertFalse(vm.goal('cold',a))
        a.update(vm.markers('SunOS Release 5.11'))
        self.assertTrue(vm.goal('after-kernel',a))
        self.assertFalse(vm.goal('at-loader',a))
        a.update(vm.markers('openindiana login: '))
        self.assertTrue(vm.goal('cold',a))
        self.assertFalse(vm.goal('after-kernel',a))
        self.assertFalse(vm.goal('cold',a|vm.markers('panic[cpu0]')))
        self.assertFalse(vm.goal('cold',vm.markers('OpenIndiana recovery shell')))
        self.assertFalse(vm.goal('cold',vm.markers('cannot mount root login: SunOS Release 5.11')))

    def test_release(self):
        self.assertTrue((vm.CI/'prepare.py').is_file())
        self.assertEqual(vm.HASH,'9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82')
        pins=vm.json.loads((vm.CI/'pins.json').read_text())
        self.assertEqual(pins['release'],'2.1.6')
        self.assertEqual(len([s for s,_ in pins['image'] if s.startswith(vm.IMAGE+'.zst')]),3)


if __name__=='__main__':
    unittest.main(verbosity=2)
