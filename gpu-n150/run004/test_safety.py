"""All addresses synthesized. Never submit to a device."""
import unittest
from dataclasses import replace
from safety import Console, Device, Cookie, Span, Refused, PAGE, FRAME, connector

MB=1024**2
fb=Span('pa',256*MB,FRAME)
ap=Span('aperture',8*1024*MB,256*MB)
screen=Console(ap,Span('aperture',ap.start+4*MB,FRAME),
               tuple(Span('pa',fb.start+n,PAGE) for n in range(0,FRAME,PAGE)),(fb,))
regions=(('BAR0',Span('pa',6*1024*MB,16*MB)),('BAR2',Span('pa',ap.start,ap.length)),
         ('RMRR',Span('pa',512*MB,68*MB)),('ACPI',Span('pa',64*MB,PAGE)))
mapping=Cookie(1,1,Span('iova',3*MB,PAGE),Span('pa',8*MB,PAGE))
va=Span('ppgtt',1<<44,PAGE)


class Protection(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(screen.protect(),Span('ggtt',4*MB,FRAME))
        self.assertEqual(len(screen.backing),2250)

    def test_incomplete(self):
        for bad in [dict(backing=()),dict(backing=screen.backing[:-1]+(screen.backing[0],)),
                    dict(reserved=()),dict(reserved=(replace(fb,length=FRAME-PAGE),)),
                    dict(geometry=(1200,1920,4799,32)),dict(logical=(1920,1200,2)),
                    dict(window=replace(screen.window,start=ap.start+ap.length-FRAME+PAGE)),
                    dict(window=replace(screen.window,length=FRAME-PAGE)),
                    dict(window=replace(screen.window,domain='pa'))]:
            with self.assertRaises(Refused):
                replace(screen,**bad).protect()

    def test_no_takeover(self):
        self.assertTrue(screen.permit('offline'))
        for e in ('headless','display','probe','attach','touch-mmio','rebind-ggtt',
                  'install','hotplug','panic','change-input','modeset','remove-vgatext'):
            self.assertFalse(screen.permit(e))

    def test_input(self):
        self.assertEqual(screen.transform('relative',-4,7),(-4,7))
        self.assertEqual(screen.transform('panel-absolute',0,0),(0,1199))
        self.assertEqual(screen.transform('panel-absolute',1199,1919),(1919,0))
        with self.assertRaises(Refused):
            screen.transform('panel-absolute',1200,0)

    def test_transport(self):
        self.assertEqual(connector('eDP','eDP',True),'eDP')
        self.assertEqual(connector('DSI','DSI',True),'DSI')
        for args in [('eDP',None,True),('eDP','DSI',True),('DSI','DSI',False),
                     (None,None,False),('EDID','EDID',True)]:
            self.assertEqual(connector(*args),'UNKNOWN')

    def test_ownership(self):
        for invalid in [regions[:2],regions[1:],regions+regions,regions[::2]]:
            with self.assertRaises(Refused):
                Device(1,screen,invalid,'verified')
        with self.assertRaises(Refused):
            Device(1,screen,regions,'unknown')


class Lifetime(unittest.TestCase):
    def setUp(self):
        self.d=Device(1,screen,regions,'verified')
        self.d.create('a',mapping)
        self.d.bind('a','ppgtt',1,va)
        self.key='ppgtt',1,va

    def reject(self,fn,*args,**kwargs):
        with self.assertRaises(Refused):
            fn(*args,**kwargs)

    def test_iterable_snapshot(self):
        d=Device(1,screen,iter(regions),'verified')
        self.assertEqual(len(d.reserved),len(regions)+1)
        for _,span in regions:
            self.reject(d.create,'b',replace(mapping,pa=replace(span,length=PAGE)))

    def test_strict_ids(self):
        self.reject(self.d.submit,True,va,'a')
        self.reject(self.d.prime,'a',True)
        self.reject(replace(mapping,generation=True).check,1,1,self.d.reserved)
        self.reject(replace(mapping,domain=1.0).check,1,1,self.d.reserved)
        t=self.d.submit(1,va,'a')
        self.reject(self.d.complete,(True,1,t[2]))
        self.d.complete(t)

    def test_bar_alignment(self):
        x=replace(regions[0][1],start=regions[0][1].start+PAGE)
        self.reject(Device,1,screen,(('BAR0',x),)+regions[1:],'verified')

    def test_domains(self):
        for item in [dict(domain=2),dict(generation=2),dict(bounce=True),
                     dict(iova=replace(mapping.iova,domain='pa')),
                     dict(iova=replace(mapping.iova,length=2*PAGE)),
                     dict(pa=Span('pa',(1<<39)-PAGE,PAGE))]:
            self.reject(replace(mapping,**item).check,1,1,self.d.reserved)
        for span in self.d.reserved:
            self.reject(replace(mapping,pa=replace(span,length=PAGE)).check,1,1,self.d.reserved)
        self.reject(mapping.pa.collision,mapping.iova)

    def test_double_mapping(self):
        self.reject(self.d.create,'b',mapping)
        self.reject(self.d.bind,'a','ppgtt',1,va)
        self.reject(self.d.bind,'a','ggtt',1,va)
        self.reject(self.d.bind,'a','ppgtt',1,replace(va,start=1<<48))
        self.reject(self.d.bind,'a','ppgtt',2,va,synced=False)
        self.reject(self.d.bind,'a','ggtt',0,Span('ggtt',4*MB,PAGE))
        self.d.bind('a','ggtt',0,Span('ggtt',4*MB+FRAME,PAGE))

    def test_context_isolation(self):
        b=Cookie(1,1,Span('iova',7*MB,PAGE),Span('pa',9*MB,PAGE))
        self.d.create('b',b)
        self.d.bind('b','ppgtt',2,va)
        self.reject(self.d.submit,1,va,'b')
        ta=self.d.submit(1,va,'a')
        tb=self.d.submit(2,va,'b')
        self.assertNotEqual(ta,tb)
        self.d.complete(tb)
        self.assertEqual(self.d.objects['a']['fence'],ta)

    def test_prime_userptr(self):
        self.reject(self.d.create,'b',mapping,source='userptr')
        self.reject(self.d.create,'b',mapping,zeroed=False)
        self.reject(self.d.prime,'a',2)
        self.d.prime('a',1)
        self.d.close('a')
        self.assertEqual(self.d.objects['a']['refs'],1)
        self.reject(self.d.close,'a')
        self.d.unbind(self.key,True)
        self.d.close('a')
        self.assertNotIn('a',self.d.objects)

    def test_fence(self):
        token=self.d.submit(1,va,'a')
        self.reject(self.d.submit,1,va,'a')
        self.reject(self.d.unbind,self.key,True)
        self.reject(self.d.close,'a')
        self.d.complete(token)
        self.reject(self.d.complete,token)
        self.reject(self.d.unbind,self.key,False)
        self.d.unbind(self.key,True)
        self.reject(self.d.submit,1,va,'a')

    def test_failed_fence(self):
        self.d.complete(self.d.submit(1,va,'a'),error=True)
        self.reject(self.d.submit,1,va,'a')
        self.reject(self.d.prime,'a',1)

    def test_timeout(self):
        t=self.d.submit(1,va,'a')
        self.d.timeout()
        self.reject(self.d.complete,t)
        self.reject(self.d.recover,False,True)
        self.reject(self.d.recover,True,False)
        self.reject(self.d.close,'a')
        self.d.recover(True,True)
        self.assertTrue(self.d.objects['a']['poisoned'])
        self.d.close('a')
        self.reject(self.d.create,'a',mapping)
        self.d.create('a',replace(mapping,generation=2))
        self.d.bind('a','ppgtt',1,va)
        self.reject(self.d.complete,t)
        self.assertNotEqual(t,self.d.submit(1,va,'a'))


if __name__=='__main__':
    unittest.main()
