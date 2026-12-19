from pathlib import Path
import tempfile,unittest,sys,difflib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import desktop12 as d,front12 as f,joint12 as j


class Front(unittest.TestCase):
    def test_patch(self):
        old=(d.OLD/'upstream/dri_sw_winsys.c').read_text()
        new=f.transform(old)
        self.assertNotIn('getenv',new)
        self.assertNotIn('glFinish',new)
        self.assertIn('OI12_REFERENCE',f.transform(old,True))
        self.assertEqual(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
            fromfile='a/'+f.REL,tofile='b/'+f.REL)),(f.HERE/'mesa-front.diff').read_text())
        with self.assertRaises(ValueError):f.transform(old.replace('unsigned map_flags;', ''))

    def test_same_client(self):
        with tempfile.TemporaryDirectory() as h:
            p=Path(h)
            client=j.generate(p).read_text()
            probe=(p/'probe11.h').read_text()
            old=(j.OLD/'probe11.h').read_text()
            self.assertEqual([x for x in probe.splitlines() if 'GL12 ' not in x],old.splitlines())
            self.assertIn('present11(root)',client)
            self.assertNotIn('OI12_REFERENCE',client+probe)
            self.assertNotIn('relocated9',client)

    def test_qualifier(self):
        lines=['BUFFERS double=0 draw=1028 read=1028 error=0',
               'RENDERER=softpipe version=3.3 (Compatibility Profile) Mesa 26.2.7 direct=1',
               'EXT DRI3 0','CLOSE PASS','PRESENT version=1.2','FOCUS RESIZE EXPOSE XTEST-POINTER PASS']
        for n in range(1,9):
            key=f'{n} {2+n%2}'
            lines.extend(['SUBMIT '+key,'COMPLETE '+key+f' {n} {n}','IDLE '+key,
                          'RELEASE '+key+f' {n*0x010509:06x}'])
        for i in range(2):
            for row in d.client11.pixels():
                _,n,x,y,gy,c,_=row.split()
                lines.append(f'SCISSOR {i} {n} {x} {gy} {c} {c} 0')
            lines.extend([f'SCISSOR_RESULT {i} 0',f'FULL_RASTER {i} pixels=1024 differences=0',
                          f'GL_STATUS {i} draw=0 read=0'])
        data='\n'.join([*lines,*d.client11.pixels()])
        self.assertEqual(j.check(data,'candidate',False)['frames'],8)
        for before,after in [('draw=1028','draw=1029'),('read=1028','read=1029'),('error=0','error=1281'),
                              ('SCISSOR 0','MISSING 0'),('ff0000 ff0000 0','ff0000 ff0000 1282'),
                              ('differences=0','differences=1'),('COMPLETE 8','COMPLETE 7')]:
            with self.subTest(before=before),self.assertRaises(ValueError):
                j.check(data.replace(before,after,1),'candidate',False)
        with self.assertRaises(ValueError):j.check(data,'candidate')
