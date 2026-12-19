from dataclasses import replace
import subprocess as sp
import tempfile,unittest
from pathlib import Path
from dsi10 import parse,Chain
from panel9 import decoder
from test_vbt import fixture
from test_witness import artificial
from test_panel9 import tables


def entries(slot=0,v=256,paired=False,turn=3):
    data=tables(slot) if paired else artificial(slot,turn)
    child=data[0][1]
    child[5]=8
    if v<256:
        child[4]=39
        child.pop()
    data[1]=(40,bytes([slot,255]))
    if v>=239:
        data[2][1].extend(bytes(32))
    data[3][1][122*slot+3]^=3
    if paired:
        # Relocate the synthetic 41 pointers for the actual preceding blocks.
        ptr=data[-2][1]
        delta=1+(32 if v>=239 else 0)-(v<256)
        for k in range(1,148,3):
            ptr[k:k+2]=(int.from_bytes(ptr[k:k+2],'little')+delta).to_bytes(2,'little')
    return data


class DSI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=tempfile.TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        lib=Path(d.name)/'lfp.so'
        src=Path(__file__).resolve().parents[1]/'run009/lfp9.c'
        sp.run(['gcc','-std=c11','-Wall','-Werror','-shared','-fPIC',src,'-o',lib],check=True)
        cls.compare=staticmethod(decoder(lib))

    def test_pairing(self):
        for v in range(236,257):
            for slot in range(6):
                for pair in (False,True):
                    r=parse(fixture(entries(slot,v,pair),v),self.compare)
                    self.assertEqual((r.port,r.slot,r.stride),('A',slot,39+(v==256)))
                    self.assertEqual(r.panel.timing,'GDTD + LFP' if pair else 'GDTD only')
                    self.assertFalse(r.permitted)

    def test_version_and_stride(self):
        for v in (235,236,255,257,263):
            with self.assertRaises(ValueError):
                parse(fixture(entries(),v),self.compare)
        for i in range(46):
            a=entries()
            del a[0][1][i:]
            if i<45:
                with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)
        for i in range(39,42):
            if i==40:continue
            a=entries()
            a[0][1][4]=i
            with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)

    def test_ambiguity(self):
        for pos,value in [(5,0),(5,128),(7,1),(15,2),(21,22),(21,23),(21,24),(29,1),(34,1),(38,2)]:
            a=entries()
            a[0][1][pos]=value
            with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)
        for i in range(6):
            a=entries()
            a[1]=(40,bytes([0,i]))
            with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)
        a=entries()
        a[0][1].extend(a[0][1][5:])
        with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)

    def test_light(self):
        for i in range(6):
            for pos,value in [(113+i,3),(113+i,18),(257+i,16),(131+i*4,1),(195+i*4,1)]:
                a=entries(i)
                a[2][1][pos]=value
                with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)
            for bit in (1,2):
                a=entries(i)
                a[3][1][122*i+3]^=bit
                with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)
        a=entries()
        a[2][1].pop()
        with self.assertRaises(ValueError):parse(fixture(a,256),self.compare)

    def test_chain(self):
        route=parse(fixture(entries(),256),self.compare)
        graph=Chain(route)
        for name in graph.order:
            r=graph.request()
            self.assertEqual(r.stage,name)
            graph.receive(replace(r))
        self.assertEqual(graph.state,'matched in memory')
        graph.cancel(graph.ticket)
        for name in reversed(graph.order):
            with self.assertRaises(ValueError):graph.undo(object(),name,True)
            graph.undo(graph.ticket,name,True)
        self.assertEqual(graph.state,'released')
        with self.assertRaises(ValueError):graph.request()

    def test_mismatch_and_cancel(self):
        r=parse(fixture(entries(),256),self.compare)
        for i in range(3):
            for change in (None,dict(port='B'),dict(slot=False),dict(link=r.link[:-1]+(bytes(28),)),
                           dict(pulse=r.pulse[:2]+(False,)+r.pulse[3:]),dict(stage='bad'),
                           dict(ticket=object()),dict(upstream=object()),dict(identity='other')):
                g=Chain(r)
                for _ in range(i):g.receive(g.request())
                item=g.request()
                with self.assertRaises(ValueError):
                    g.receive(None if change is None else replace(item,**change))
                self.assertEqual(g.state,'held')
                with self.assertRaises(ValueError):g.receive(None)
                for stage in reversed(g.order[:i+1]):
                    with self.assertRaises(ValueError):g.undo(g.ticket,stage,False)
                    with self.assertRaises(ValueError):g.undo(g.ticket,stage,1)
                    g.undo(g.ticket,stage,True)
                self.assertEqual(g.state,'released')

    def test_identity(self):
        class Alias:
            def __eq__(self,v):return True
        r=parse(fixture(entries(),256),None)
        for key in ('ticket','stage','upstream','port','identity'):
            g=Chain(r)
            with self.assertRaises(ValueError):
                g.receive(replace(g.request(),**{key:Alias()}))
            self.assertEqual(g.state,'held')

    def test_options(self):
        for v in (236,239,240,256):
            length=30 if v<240 else 34
            for n in range(1,36):
                a=entries(v=v)
                a[1]=(40,(b'\0\xff'+bytes(33))[:n])
                if n in (2,length):self.assertEqual(parse(fixture(a,v),None).slot,0)
                else:
                    with self.assertRaises(ValueError):parse(fixture(a,v),None)
            for i in range(26,length):
                opt=bytearray(b'\0\xff'+bytes(length-2))
                opt[i]=1
                a[1]=(40,opt)
                with self.assertRaises(ValueError):parse(fixture(a,v),None)
        a=entries()
        a[1]=(40,bytes([255,255]))
        with self.assertRaises(ValueError):parse(fixture(a,256),None)
        a=entries()
        a[0][1].extend(a[0][1][5:])
        a[0][1][45]=128
        with self.assertRaises(ValueError):parse(fixture(a,256),None)
        with self.assertRaisesRegex(ValueError,'LFP comparison required'):
            parse(fixture(entries(paired=True),256),None)

    def test_reserved_config(self):
        for byte,mask in ((2,2),(4,2),(5,128),(8,2),(9,128),(10,1)):
            a=entries()
            a[3][1][byte]|=mask
            with self.assertRaisesRegex(ValueError,'MIPI reserved'):parse(fixture(a,256),None)

    def test_inflight_cancel(self):
        r=parse(fixture(entries(),256),None)
        for i in range(3):
            g=Chain(r)
            for _ in range(i):g.receive(g.request())
            current=g.request()
            with self.assertRaises(ValueError):g.request()
            g.cancel(g.ticket)
            with self.assertRaises(ValueError):g.receive(current)
            self.assertEqual(g.pending,list(g.order[:i+1]))
            self.assertEqual(g.state,'held')
            with self.assertRaises(ValueError):g.undo(g.ticket,current.stage,False)
            for stage in reversed(g.order[:i+1]):g.undo(g.ticket,stage,True)
            self.assertEqual(g.state,'released')

    def test_duplicate_reply(self):
        g=Chain(parse(fixture(entries(),256),None))
        with self.assertRaises(ValueError):g.receive(None)
        x=g.request()
        g.receive(x)
        with self.assertRaises(ValueError):g.receive(x)
        self.assertEqual(g.pending,['host'])
        g.request()
        with self.assertRaises(ValueError):g.receive(x)
        self.assertEqual(g.pending,['host','encoder'])
        self.assertEqual(g.state,'held')
