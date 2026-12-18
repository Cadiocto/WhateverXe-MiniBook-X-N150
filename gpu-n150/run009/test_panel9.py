"""Generated timings, not values for programming any display."""
from pathlib import Path
from struct import pack,pack_into
import subprocess as sp
import tempfile,unittest
import panel9 as p
from test_witness import artificial
from test_vbt import fixture
HERE=Path(__file__).resolve().parent


def tables(index=0,tail=True,gap=6,flags=0,reverse=False):
    base=artificial(index,2)
    modes=bytearray(base[-1][1])
    # Deliberately use nonzero high bits, even in sync offsets and sizes.
    pack_into('<I10HB3x',modes,2+28*index,130000+10*index,
              1200,900,300,518,1920,106,38,53,310,510,flags<<6)
    base[-1]=(58,modes)
    ptr=bytearray(148)
    ptr[0]=3
    dt=pack('<H',13000+index)+bytes.fromhex(
        'b0 84 43 80 6a 70 2c 06 65 6b 36 fe 11 00')+bytes([0,0x98|(flags<<5)])
    fp=pack('<HH',1200,1920)+bytes(26+gap)+b'\xff\xff'
    row=fp+dt+pack('<HH6x',0x1234,0xabcd)
    block=bytearray(row*16)
    pos=22+sum(3+len(x) for k,x in base)+(0 if reverse else 3+len(ptr))+3
    for i in range(16):
        lo=pos+i*len(row)
        pack_into('<HBHBHB',ptr,1+9*i,lo,32,lo+len(fp),18,lo+len(fp)+18,10)
    if tail:
        pack_into('<HB',ptr,145,pos+len(block),13)
        block.extend(b'x'*208)
    extra=[(41,ptr),(42,block)]
    return base+(extra[::-1] if reverse else extra)


class Panel9(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        lib=Path(tmp.name)/'lfp.so'
        sp.run(['gcc','-std=c11','-Wall','-Wextra','-Wconversion','-Werror','-pedantic',
                '-ffreestanding','-fPIC','-shared','-Wl,-z,defs',HERE/'lfp9.c','-o',lib],check=True)
        cls.compare=staticmethod(p.decoder(lib))

    def test_paired(self):
        for i in range(6):
            for f in range(4):
                for gap in (0,6):
                    for tail in (False,True):
                        for reverse in (False,True):
                            raw=fixture(tables(i,tail,gap,f,reverse),256)
                            with self.assertRaises(ValueError):
                                p.panel.describe(raw)
                            m=p.reconcile(raw,self.compare)
                            self.assertEqual((m.profile.index,m.timing,m.controller),(i,'GDTD + LFP',0))
                            self.assertFalse(m.profile.permitted or m.permitted)

    def test_v3_and_single_table(self):
        for i in range(6):
            b=fixture(artificial(i),236)
            self.assertEqual(p.reconcile(b,self.compare).profile,p.panel.describe(b))
            for n in (-1,-2):
                rows=tables(i)
                del rows[n]
                with self.assertRaises(ValueError):
                    p.reconcile(fixture(rows,256),self.compare)
        b=bytearray(fixture(tables(),256))
        with self.assertRaises(ValueError):
            p.reconcile(b,self.compare)
        b[-1]^=1
        with self.assertRaises(ValueError):
            p.reconcile(bytes(b),self.compare)

    def test_positions(self):
        for i in range(148):
            rows=tables()
            rows[-2][1][i]^=1
            with self.assertRaises(ValueError,msg=i):
                p.reconcile(fixture(rows,256),self.compare)
        for i in range(16):
            rows=tables()
            rows[-1][1][i*66+37]=0
            with self.assertRaises(ValueError):
                p.reconcile(fixture(rows,256),self.compare)

    def test_selected(self):
        for k,r in [(58,range(28)),(42,[0,1,2,3,*range(38,56)])]:
            for n in r:
                rows=tables(5)
                dict(rows)[k][n+(142 if k==58 else 330)]^=1
                with self.assertRaises(ValueError,msg=(k,n)):
                    p.reconcile(fixture(rows,256),self.compare)
        for k,n in [(42,56),(42,58),(43,113)]:
            rows=tables()
            dict(rows)[k][n:n+2]=bytes(2)
            with self.assertRaises(ValueError):
                p.reconcile(fixture(rows,256),self.compare)

    def test_shorter_complete_tables(self):
        for count in range(1,7):
            rows=tables()
            ptr,b,d=[bytes(dict(rows)[k]) for k in (41,42,58)]
            offset=int.from_bytes(ptr[1:3],'little')
            end=2+28*count
            self.assertEqual(self.compare(ptr,len(ptr),b,len(b),offset,d[:end],end,0),0)
            self.assertNotEqual(self.compare(ptr,len(ptr),b,len(b),offset,d[:end],end,count),0)

    def test_bounds(self):
        rows=tables(5)
        ptr,b,d=[bytes(dict(rows)[k]) for k in (41,42,58)]
        offset=int.from_bytes(ptr[1:3],'little')
        args=[ptr,len(ptr),b,len(b),offset,d,len(d),5]
        self.assertEqual(self.compare(*args),0)
        for pos in (1,3,6):
            for i in range(args[pos]):
                partial=args.copy()
                partial[pos-1]=partial[pos-1][:i]
                partial[pos]=i
                self.assertNotEqual(self.compare(*partial),0)
        for pos,bad in [(0,None),(2,None),(4,65535),(4,24),(5,None),(7,6),(7,255)]:
            partial=args.copy()
            partial[pos]=bad
            self.assertNotEqual(self.compare(*partial),0)
