import copy,json,tempfile,sys,unittest
from pathlib import Path
from contract import PC,VA,GPU,ROOT,STEPS,check_plan,check_pc
sys.path.insert(0,str(GPU/'ci'))
from request_input import read_request, RequestError


class Qualification(unittest.TestCase):
    def setUp(self):
        self.rows={k:dict(status='PASS',rc=0) for k in STEPS}
        self.rows['final']['pkg']={**PC,**VA}
        self.pc={k:dict(dir=ROOT/'prefix/lib/pkgconfig',lib=ROOT/'prefix/lib',version=v)
                 for k,v in PC.items()}

    def test_orders(self):
        check_plan('UNIFIED',self.rows)
        self.assertLess(STEPS.index('mesa'),STEPS.index('xorg'))
        self.assertLess(STEPS.index('mesa'),STEPS.index('va_x11'))
        keys=STEPS.copy()
        keys.remove('mesa')
        keys.insert(keys.index('va_x11')+1,'mesa')
        with self.assertRaises(ValueError):
            check_plan('UNIFIED',{k:self.rows[k] for k in keys})

    def test_profile(self):
        with self.assertRaises(ValueError):
            check_plan('ABC',self.rows)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'request.json'
            for stage,scope in [('R9-U01','ABC'),('R9-U00','UNIFIED'),('R9-U01','AB')]:
                f.write_text(json.dumps(dict(stage=stage,scope=scope)))
                with self.assertRaises(RequestError):
                    read_request(f)
            f.write_text('{"stage":"R9-U01","scope":"UNIFIED"}')
            self.assertEqual(read_request(f)['scope'],'UNIFIED')
        self.assertEqual(read_request(GPU/'evidence/run009/R8-S10-request.json')['stage'],'R8-S10')

    def test_version(self):
        self.rows['final']['pkg']['gl']='21.3.9'
        with self.assertRaises(ValueError):
            check_plan('UNIFIED',self.rows)

    def test_path(self):
        check_pc(self.pc,ROOT/'prefix',PC)
        for key in ('lib','dir'):
            for path in ('/usr/lib/amd64','/var/tmp/fake/prefix/lib'):
                altered=copy.deepcopy(self.pc)
                altered['egl'][key]=path
                with self.assertRaises(ValueError):
                    check_pc(altered,ROOT/'prefix',PC)

    def test_missing(self):
        for name in STEPS:
            with self.assertRaises(ValueError):
                check_plan('UNIFIED',{k:v for k,v in self.rows.items() if k!=name})

    def test_false_success(self):
        for state in [dict(rc=1),dict(error='FAIL'),dict(status='IN PROGRESS')]:
            rows=copy.deepcopy(self.rows)
            rows['media'].update(state)
            with self.assertRaises(ValueError):
                check_plan('UNIFIED',rows)


class Relocation(unittest.TestCase):
    def setUp(self):
        import relocate as r
        self.r=r
        self.n='lib/dri/iHD_drv_video.so'
        self.row=dict(elf='ELFCLASS64 ELFDATA2LSB EM_AMD64',original='1'*64,sha256='2'*64,
            dynamic='[0] NEEDED 0x1 libdrm.so.2\n[1] SONAME 0x2 iHD_drv_video.so\n'+
                    '[2] RUNPATH 0x3 '+r.runpath(self.n)+'\n[3] RPATH 0x3 '+r.runpath(self.n),
            ldd=dict(rc=0,text='\tlibdrm.so.2 =>\t '+str(r.MOVED/'lib/drm/../libdrm.so.2')))

    def test_native_editor(self):
        r=self.r
        commands=[r.edit_command(n) for n in r.c.RUNTIME]
        self.assertEqual(len(commands),25)
        self.assertEqual(commands[0],['/usr/bin/elfedit','-e',
           'dyn:runpath $ORIGIN/../../..:/usr/gcc/14/lib/amd64:/usr/clang/21/lib',
           str(ROOT/'pack9/lib/xorg/modules/drivers/modesetting_drv.so')])
        r.editor_trace(commands)
        for tool in ('elfedit','/usr/gnu/bin/elfedit'):
            with self.assertRaises(ValueError):
                r.editor_trace([[tool,*commands[0][1:]],*commands[1:]])
        for bad in (commands[:-1],commands[::-1],commands+[commands[0]]):
            with self.assertRaises(ValueError):
                r.editor_trace(bad)
        with self.assertRaises(ValueError):
            r.edit_command('/usr/lib/amd64/libGL.so.1')

    def test_move(self):
        self.r.elf_record(self.n,self.row)
        for key in ('ELFCLASS64','EM_AMD64','RUNPATH','RPATH ','iHD_drv_video.so','ORIGIN'):
            row=self.row.copy()
            for field in ('dynamic','elf'):
                row[field]=row[field].replace(key,'OTHER') if key!='RPATH ' else row[field].replace(
                    'RPATH 0x3 $ORIGIN','RPATH 0x3 /usr')
            with self.assertRaises(ValueError,msg=key):
                self.r.elf_record(self.n,row)

    def test_not_resolved(self):
        for p in ('/usr/lib/amd64/libdrm.so.2','(file not found)',str(ROOT/'prefix/lib/libdrm.so.2')):
            self.row['ldd']['text']='libdrm.so.2 => '+p
            with self.assertRaises(ValueError):
                self.r.elf_record(self.n,self.row)

    def test_provider(self):
        path=str(self.r.MOVED/self.n)
        drm=str(self.r.MOVED/'lib/libdrm.so.2')
        result=dict(rc=0,text='OPEN\t'+path+'\n'+''.join('SYMBOL\t'+path+'\t'+k+'\t'+v+'\n'
           for k,v in [('__vaDriverInit_1_22',path),('mosdrmIoctl',path),
                        ('drmIoctl',drm),('drmGetDevice2',drm)]))
        self.assertEqual(self.r.library_result([self.n[4:]],result),4)
        for change in (dict(rc=1),dict(text=result['text'].replace(drm,path)),
                       dict(text=result['text'].replace('drmIoctl','drmIoctl2'))):
            with self.assertRaises(ValueError):
                self.r.library_result([self.n[4:]],dict(result,**change))

    def test_abi(self):
        from source9 import abi,ABI
        with tempfile.TemporaryDirectory() as d:
            header=Path(d)/'xf86Module.h'
            lines=''.join('#define ABI_%s_VERSION SET_ABI_VERSION(%d, %d)\n'%(k,*v)
                          for k,v in ABI.items())
            header.write_text(lines)
            self.assertEqual(abi(header),ABI)
            for tag in ('XINPUT','VIDEODRV','EXTENSION','ANSIC'):
                header.write_text(lines.replace(tag,'OLD'))
                with self.assertRaises(ValueError):
                    abi(header)


class NegativeCI(unittest.TestCase):
    def test_request_missing(self):
        import replay9
        self.assertEqual(replay9.replay(broken='missing'),'FAIL')

    def test_no_trials(self):
        import replay9
        self.assertEqual(replay9.replay(broken='trials'),'FAIL')

    def test_fabricated_pass(self):
        import replay9
        self.assertEqual(replay9.replay(broken='fabricated'),'FAIL')
