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


def user(d, pid):
    p=d.process(pid)
    f=d.open_file(p,1)
    return p,f,d.context(p,f,1)


def certify(d, *segments, **kw):
    from safety import Translation
    return d.certify(Translation(d.domain,d.generation,segments,True,True,**kw))


def allocate(d, actor, number, cookie, **kw):
    m=certify(d,cookie,ggtt_inactive=True)
    return d.create(actor,number,m,(cookie,),cookie.pa.length,zeroed=kw.pop('zeroed',True),**kw)


class Lifetime(unittest.TestCase):
    def setUp(self):
        self.d=d=Device(1,screen,regions,'verified')
        self.p=user(d,1)
        self.q=user(d,2)
        self.a=allocate(d,self.p,1,mapping)
        d.bind(self.p,self.a,va,synced=True)

    def reject(self,fn,*args,**kwargs):
        with self.assertRaises(Refused):
            fn(*args,**kwargs)

    def test_iterable_snapshot(self):
        d=Device(1,screen,iter(regions),'verified')
        self.assertEqual(len(d.reserved),len(regions)+1)
        for _,span in regions:
            self.reject(certify,d,replace(mapping,pa=replace(span,length=PAGE)))

    def test_strict_ids(self):
        d,p,a=self.d,self.p,self.a
        self.reject(d.submit,(*p[:2],True),a,va)
        self.reject(d.import_bo,self.q,d.export(p,a,self.q),True)
        self.reject(replace(mapping,generation=True).check,1,1,d.reserved)
        self.reject(replace(mapping,domain=1.0).check,1,1,d.reserved)
        t=d.submit(p,a,va)
        self.reject(d.complete,(True,1,t.serial))
        d.complete(t)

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
        d,p,a=self.d,self.p,self.a
        self.reject(allocate,d,p,2,mapping)
        self.reject(d.bind,p,a,va,synced=True)
        self.reject(d.bind,p,a,Span('ggtt',1,PAGE),synced=True)
        self.reject(d.bind,p,a,replace(va,start=1<<48),synced=True)
        self.reject(d.bind,p,a,replace(va,start=va.start+PAGE),synced=False)
        self.reject(d.bind,p,a,Span('ggtt',4*MB,PAGE),synced=True)
        d.bind(p,a,Span('ggtt',4*MB+FRAME,PAGE),synced=True)

    def test_context_isolation(self):
        d,p,q,a=self.d,self.p,self.q,self.a
        b=allocate(d,q,1,Cookie(1,1,Span('iova',7*MB,PAGE),Span('pa',9*MB,PAGE)))
        d.bind(q,b,va,synced=True)
        self.reject(d.submit,p,b,va)
        ta=d.submit(p,a,va)
        tb=d.submit(q,b,va)
        self.assertNotEqual(ta,tb)
        d.complete(tb)
        self.assertIs(d.objects[a]['fence'],ta)

    def test_prime_userptr(self):
        d,p,q,a=self.d,self.p,self.q,self.a
        self.reject(allocate,d,p,2,mapping,source='userptr')
        self.reject(allocate,d,p,2,mapping,zeroed=False)
        offer=d.export(p,a,q)
        self.reject(d.import_bo,q,offer,2)
        h=d.import_bo(q,offer,1)
        d.bind(q,h,va,synced=True)
        t=d.submit(q,h,va)
        d.close(p,a)
        self.assertEqual(d.reap(invalidated=True),0)
        self.assertIn(a,d.objects)
        d.complete(t)
        self.reject(d.submit,q,h,va)
        self.assertEqual(d.reap(invalidated=True),1)
        self.assertNotIn(a,d.objects)

    def test_fence(self):
        d,p,a=self.d,self.p,self.a
        token=d.submit(p,a,va)
        self.reject(d.submit,p,a,va)
        self.reject(d.unbind,p,a,va,invalidate=True)
        d.complete(token)
        self.reject(d.complete,token)
        self.reject(d.unbind,p,a,va,invalidate=False)
        d.unbind(p,a,va,invalidate=True)
        self.reject(d.submit,p,a,va)

    def test_failed_fence(self):
        d,p,a=self.d,self.p,self.a
        d.complete(d.submit(p,a,va),error=True)
        self.reject(d.submit,p,a,va)
        self.reject(d.export,p,a,self.q)
        self.reject(d.reap,invalidated=True)

    def test_timeout(self):
        d,p,a=self.d,self.p,self.a
        t=d.submit(p,a,va)
        d.timeout()
        self.reject(d.complete,t)
        self.reject(d.recover,False,True)
        self.reject(d.recover,True,False)
        self.reject(d.reap,invalidated=True)
        d.recover(True,True)
        self.assertTrue(d.objects[a]['poisoned'])
        d.reap(invalidated=True)
        self.reject(allocate,d,p,1,mapping)
        b=allocate(d,p,1,replace(mapping,generation=2))
        d.bind(p,b,va,synced=True)
        self.reject(d.complete,t)
        self.assertNotEqual(t,d.submit(p,b,va))


if __name__=='__main__':
    unittest.main()
