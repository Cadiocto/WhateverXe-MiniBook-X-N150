import unittest
import resolve9 as r


class Lookup(unittest.TestCase):
    def test_closed(self):
        order=['libGL.so.1','libEGL.so.1']
        lines=['CLOSE\t'+str(r.LIB/n) for n in reversed(order)]
        self.assertEqual(r.closed(dict(rc=0,text='\n'.join(lines)),order),2)
        for log in (lines[:1],lines[::-1],lines+lines):
            with self.assertRaises(ValueError):
                r.closed(dict(rc=0,text='\n'.join(log)),order)

    def test_drm(self):
        names=['drmIoctl','drmGetDevice2','drmFreeDevice']
        lines=[f"2: binding file={r.LIB}/dri/iHD_drv_video.so to file={r.LIB}/dri/../libdrm.so.2: symbol '{n}'"
               for n in names]
        self.assertEqual(list(r.bound(lines)),names)
        for bad in (lines[1:],lines+[lines[0].replace('dri/../libdrm','other')]):
            with self.assertRaises(ValueError):
                r.bound(bad)

    def test_glx(self):
        name=str(r.LIB/'libGL.so.1')
        lines=['OPEN\t'+name]+['SYMBOL\t'+name+'\t'+n+'\t'+name for n in r.clients()]+['CLOSE\t'+name]
        def probe(items,rc=0):
            return r.glx(dict(rc=rc,text='\n'.join(items)))
        self.assertEqual(probe(lines),310)
        for test in (lines[:2]+lines[3:],lines[:-1],lines+lines,[s.replace(name,'/usr/lib/libGL.so.1') for s in lines]):
            with self.assertRaises(ValueError):
                probe(test)
        with self.assertRaises(ValueError):
            probe(lines,-6)
