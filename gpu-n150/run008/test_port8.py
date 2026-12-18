import io
import tempfile
from pathlib import Path
import unittest
from port import edit


class Anchor(unittest.TestCase):
    def test_exact_or_reject(self):
        with tempfile.TemporaryDirectory() as work:
            p = Path(work)/'fixture'
            p.write_text('a\nb\n')
            log = io.StringIO()
            for before in ('c','\n'):
                with self.assertRaises(ValueError):
                    edit(p,[('a','d'),(before,'e')],log)
                self.assertEqual(p.read_text(),'a\nb\n')
            edit(p,[('a','d')],log)
            self.assertEqual(p.read_text(),'d\nb\n')
            self.assertIn('+d',log.getvalue())

    def test_only_identical_fallback(self):
        import hashlib
        import subprocess as sp
        from inputs import acquire
        url='https://dri.freedesktop.org/libdrm/libdrm-2.4.134.tar.xz'
        digest=hashlib.sha256(b'sample').hexdigest()
        def get(args):
            if args[-1]==url:
                raise sp.CalledProcessError(28,args)
            return b'sample'
        history=[]
        self.assertEqual(acquire(url,digest,history,get),b'sample')
        self.assertEqual(history[0],dict(url=url,error=28))
        self.assertEqual(history[1]['sha256'],digest)
        with self.assertRaises(ValueError):
            acquire(url,digest,[],lambda _:b'changed')

    def test_patch_audit(self):
        from patch_audit import trace
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            p=folder/'r8-mesa.log'
            for bad in ("Hunk #2 succeeded at 165 with fuzz 1.",
                        "src $ ['patch', '-i', 'another.patch']",
                        "src $ ['patch', '--fuzz=0', '-i', '22-record-regset.patch']"):
                p.write_text(bad)
                with self.assertRaises(ValueError):
                    trace(folder,[])
            p.write_text("src $ ['patch', '--fuzz=0', '-i', 'another.patch']")
            self.assertEqual(trace(folder,[]),{})

    def test_signed_block_abi(self):
        import subprocess as sp
        from port import rgtc
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/'test.c'
            base=('extern void encode(signed char *,signed char [4][4]);\n'
                  'void pack(unsigned char *dst_row){\n'
                  '      int8_t *dst = (int8_t *)dst_row;\n'
                  '         int8_t tmp[4][4];\n'
                  '         encode(dst,tmp);\n}\n')
            source.write_text('typedef char int8_t;\n'+base)
            with self.assertRaises(ValueError):
                rgtc(source,io.StringIO())
            cmd=['gcc','-fsyntax-only','-std=c11','-Werror=incompatible-pointer-types',source]
            baseline=sp.run(cmd,capture_output=True,env={'LC_ALL':'C','PATH':'/usr/bin'})
            self.assertNotEqual(baseline.returncode,0)
            self.assertIn(b'incompatible',baseline.stderr)
            source.write_text(base.replace('int8_t','signed char'))
            sp.run(cmd,check=True)

    def test_followup_scope(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
        import request_input
        from build import plan
        self.assertNotIn('mesa',plan('BC'))
        self.assertIn('media',plan('BC'))
        self.assertIn('xorg',plan('BC'))
        with tempfile.TemporaryDirectory() as work:
            f=Path(work)/'request.json'
            for scope in ('ABC','A','','C','B'):
                f.write_text('{"stage":"R8-S04","scope":"'+scope+'"}')
                with self.assertRaises(request_input.RequestError):
                    request_input.read_request(f)
            f.write_text('{"stage":"R8-S04","scope":"BC"}')
            self.assertEqual(request_input.read_request(f)['scope'],'BC')

    def test_va_targets(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
        import request_input
        import va_port
        from build import plan
        self.assertEqual(len(va_port.TARGETS),10)
        db=[dict(file='/vendor/'+name,output=name+'.o') for name in sorted(va_port.TARGETS)]
        self.assertEqual(set(va_port.selection(db)),va_port.TARGETS)
        for i in range(len(db)):
            with self.assertRaises(ValueError):
                va_port.selection(db[:i]+db[i+1:])
        self.assertNotIn('xorg',plan('C'))
        self.assertNotIn('mesa',plan('C'))
        with tempfile.TemporaryDirectory() as work:
            f=Path(work)/'request.json'
            for scope in ('ABC','BC','B'):
                f.write_text('{"stage":"R8-S05","scope":"'+scope+'"}')
                with self.assertRaises(request_input.RequestError):
                    request_input.read_request(f)

    def test_va_indices(self):
        import va_port
        name='codechal_huc_cmd_initializer.cpp'
        source='uint8_t i; int8_t i; int8_t item;'
        self.assertEqual(va_port.adapt(name,source),'uint8_t i; signed char i; int8_t item;')
        with self.assertRaises(ValueError):
            va_port.adapt(name,source+source)

    def test_joint_prefix_order(self):
        from build import plan
        self.assertNotIn('desktop',plan('ABC'))
        self.assertNotIn('desktop',plan('BC'))
        together=plan('AB')
        self.assertEqual(len(together),len(set(together)))
        self.assertLess(together.index('mesa'),together.index('xorg'))
        self.assertEqual(together[-2:],['desktop','final'])
        self.assertNotIn('media',together)

    def test_s05_absolute_ninja_outputs(self):
        import json
        import va_port
        record=Path(__file__).resolve().parents[1]/'evidence/run008/R8-S05-trials.json'
        selected=json.loads(record.read_text())['media']['focus']
        root=Path('/var/tmp/oi-gpu.native/components/media-build')
        relative=sorted(str(Path(obj).relative_to(root))
                        for group in selected.values() for obj in group)
        self.assertEqual(len(selected),15)
        listing=[name+': CXX_COMPILER__test_Release' for name in relative]
        def match(lines):
            return va_port.graph_targets(root,selected,'\n'.join(lines))
        self.assertEqual(match(listing),relative)
        for malformed in (listing[1:],listing+listing[:1],listing+[str(root/listing[0])],
                          [relative[0]+': phony']+listing[1:]):
            with self.assertRaises(ValueError):
                match(malformed)
        for bad in ('../foo.c.o','/outside/foo.c.o','wrong.c.o'):
            with self.assertRaises(ValueError):
                va_port.graph_targets(root,{'foo.c':[bad]},bad+': CC')

    def test_s07_scope(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
        import request_input
        with tempfile.TemporaryDirectory() as work:
            f=Path(work)/'request.json'
            for scope in ('ABC','BC','AB','A','B',''):
                f.write_text('{"stage":"R8-S07","scope":"'+scope+'"}')
                with self.assertRaises(request_input.RequestError):
                    request_input.read_request(f)
            f.write_text('{"stage":"R8-S07","scope":"C"}')
            self.assertEqual(request_input.read_request(f)['scope'],'C')

    def test_s08_private_header(self):
        import pat
        for sdk,intel in [(b'',b''),(b'#define FAKE',b'i915')]:
            with self.assertRaises(ValueError):
                pat.compose(sdk,intel)
        text='struct item {\n int x;\n};'
        self.assertEqual(pat.fields(text,'item'),'struct item { int x; };')
        with self.assertRaises(ValueError):
            pat.fields(text+'\n'+text,'item')
    def test_s08_scope(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
        import request_input
        with tempfile.TemporaryDirectory() as work:
            f=Path(work)/'request.json'
            for scope in ('ABC','BC','AB','A','B',''):
                f.write_text('{"stage":"R8-S08","scope":"'+scope+'"}')
                with self.assertRaises(request_input.RequestError):
                    request_input.read_request(f)
            f.write_text('{"stage":"R8-S08","scope":"C"}')
            self.assertEqual(request_input.read_request(f)['scope'],'C')

    def test_s09_failures(self):
        import media_s09,va_port,re
        errors=(Path(__file__).resolve().parents[1]/'evidence/run008/R8-S08-errors.log').read_text()
        names=[Path(n).name[:-2] for n in re.findall(r'^FAILED: (\S+)',errors,re.M)]
        self.assertEqual(len(names),9)
        self.assertEqual(set(names),media_s09.TARGETS)
        db=[dict(file=n,output=str(i)+'/'+n+'.o')
            for i,n in enumerate(names+sorted(va_port.TARGETS))]
        selected=va_port.selection(db,media_s09.TARGETS)
        self.assertEqual(len(selected['mos_interface.cpp']),2)
        with self.assertRaises(ValueError):
            va_port.selection(db[1:],media_s09.TARGETS)

    def test_s09_platform_guards(self):
        from media_s09 import adapt
        line='DepGraph(Collection &_C, unsigned P) : C(_C), Policy(P)'
        self.assertNotIn('_C',adapt('DepGraph.h',line))
        with self.assertRaises(ValueError):
            adapt('DepGraph.h',line+line)
        line='for (int8_t m = 0; for (int8_t n = 2; RefFrameList[dupIdx]'
        out=adapt('decode_hevc_reference_frames.cpp',line)
        self.assertEqual(out.count('signed char'),2)
        self.assertIn('[static_cast<int>(dupIdx)]',out)
        guard='#if (!LINUX && !ANDROID)\n'
        self.assertEqual(adapt('hal_kerneldll_next.c',guard*2).count('!defined(__sun)'),2)
        with self.assertRaises(ValueError):
            adapt('hal_kerneldll_next.c',guard)
    def test_s09_scope(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
        import request_input
        with tempfile.TemporaryDirectory() as work:
            f=Path(work)/'request.json'
            for scope in ('ABC','BC','AB','A','B',''):
                f.write_text('{"stage":"R8-S09","scope":"'+scope+'"}')
                with self.assertRaises(request_input.RequestError):
                    request_input.read_request(f)
            f.write_text('{"stage":"R8-S09","scope":"C"}')
            self.assertEqual(request_input.read_request(f)['scope'],'C')
