from dataclasses import replace
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run009'))
from test_video9 import scene,empty,NV,P,Refused


class Consumer(unittest.TestCase):
    def test_equal_but_invalid(self):
        class Alias(str): pass
        p,a,b,(r,)=scene()
        t=p.submit(*r)
        p.decoded(t)
        for key in ('width','height','stride','uv','modifier','format'):
            x=getattr(NV,key)
            bad=replace(NV,**{key:Alias(x) if type(x) is str else float(x)})
            self.assertEqual(NV,bad)
            with self.assertRaises(Refused):
                p.present(t,b,1,bad)
            self.assertEqual(p.frames[t].state,'ready')
            self.assertFalse(p.queue.pending or p.device.exports)
        p.present(t,b,1,NV)
        for event in ('render','idle'):p.signal(t,event)
        p.retire(t,invalidated=True)
        p.device.close(a,r[1])
        p.device.reap(invalidated=True)
        empty(self,p)


from planes10 import Plane,show,inspect
from video9 import Surface

# Two rows of luma then one row of interleaved Cb, Cr. Independent byte fixtures.
VECTORS={
    'NV12':(('0010ebff','10519129','805af080'),
            ((0,16,235,255),(16,81,145,41),(128,90,240,128))),
    'P010':(('0000001000ebc0ff','40008000c0000001','0080005a00f04080'),
            ((0,64,940,1023),(1,2,3,4),(512,360,960,513)))}


def fixture(fmt):
    data,ref=VECTORS[fmt]
    layout=Surface(fmt,4,2,16,48)
    image=bytearray(b'\xa5'*8192)
    for off,row in zip((0,16,48),data):
        raw=bytes.fromhex(row)
        image[off:off+len(raw)]=raw
    return layout,(Plane(0,0,16),Plane(0,48,16)),bytes(image),ref


class Planes(unittest.TestCase):
    def test_exact(self):
        for fmt in VECTORS:
            s,p,image,ref=fixture(fmt)
            self.assertEqual(inspect(s,p,image),ref)
            self.assertEqual(inspect(s,p,image[:64]),ref)
            for i in [8,15,24,31,32,47,56,63,8191]:
                dirty=image[:i]+b'\x11'+image[i+1:]
                self.assertEqual(inspect(s,p,dirty),ref)
            with self.assertRaises(Refused):
                inspect(s,p,image[:63])

    def test_descriptors(self):
        for fmt in VECTORS:
            s,p,image,ref=fixture(fmt)
            for bad in [(),p[:1],p+p[:1],p[::-1],list(p),(p[0],None),
                        *[(p[0],replace(p[1],**{k:x})) for k,x in (
                        ('index',1),('index',False),('pitch',15),('pitch',16.0),
                        ('offset',16),('offset',48.0),('offset',2**32),
                        ('modifier','TILED'),('modifier','CCS'))]]:
                with self.assertRaises(Refused):inspect(s,bad,image)
            for field,value in (('uv',16),('uv',2**32),('height',1),('stride',2),
                                ('format','NV21'),('modifier','Y_TILED')):
                with self.assertRaises(Refused):inspect(replace(s,**{field:value}),p,image)
            with self.assertRaises(Refused):inspect(s,p,bytearray(image))

    def test_spare_bits(self):
        s,p,image,_=fixture('P010')
        for off in (0,16,48):
            for i in range(off,off+8,2):
                for bit in range(6):
                    dirty=image[:i]+bytes([image[i]|(1<<bit)])+image[i+1:]
                    with self.assertRaises(Refused):inspect(s,p,dirty)

    def test_interlock(self):
        for fmt in VECTORS:
            s,planes,image,ref=fixture(fmt)
            for events in [('render','idle'),('idle','render')]:
                p,a,b,(r,)=scene()
                token=p.submit(*r[:3],s)
                def send(data=image):show(p,token,b,1,s,planes,data,ref)
                with self.assertRaises(Refused):send()
                p.decoded(token)
                with self.assertRaises(Refused):send(image[:-1])
                for i in (0,16,48):
                    bad=image[:i]+bytes([image[i]^128])+image[i+1:]
                    with self.assertRaises(Refused):send(bad)
                self.assertFalse(p.queue.pending or p.device.exports)
                send()
                with self.assertRaises(Refused):send()
                p.device.exit_process(a[0])
                p.device.exit_process(b[0])
                p.signal(token,events[0])
                with self.assertRaises(Refused):p.retire(token,invalidated=True)
                p.signal(token,events[1])
                with self.assertRaises(Refused):p.retire(token,invalidated=False)
                p.retire(token,invalidated=True)
                with self.assertRaises(Refused):send()
                empty(self,p)
