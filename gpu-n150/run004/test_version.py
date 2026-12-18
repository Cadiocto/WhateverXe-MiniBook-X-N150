import unittest
import struct
from version_probe import probe, sha

from version_probe import N, OLD, NEW, CONTROL, predict


class Version(unittest.TestCase):
    def setUp(self):
        self.payload=b'Header'+b''.join(x.ljust(N,b'\0') for x in
            (b'SunOS',b'',b'5.11',OLD,b'i86pc'))+b'Footer'+OLD

    def test_isolated_copy(self):
        p=self.payload
        self.assertEqual(predict(p,6,NEW),p.replace(OLD,NEW,1))
        self.assertNotEqual(predict(p,6,CONTROL),predict(p,6,NEW))
        self.assertEqual(p.count(OLD),2)

    def test_incomplete(self):
        for p in (self.payload[:6+N*5-1],self.payload.replace(OLD,NEW),self.payload.replace(b'5.11',b'5.12')):
            with self.assertRaises(ValueError):
                predict(p,6,NEW)

    def test_two_data_sections(self):
        names=b'\0.data\0.symtab\0.strtab\0.shstrtab\0'
        names_idx=4
        data=bytearray(64+12*64)
        data[:7]=b'\x7fELF\x02\x01\x01'
        struct.pack_into('<HH',data,16,2,62)
        struct.pack_into('<Q',data,40,64)
        struct.pack_into('<HHH',data,58,64,12,names_idx)
        def add(i,name,body,kind=1,link=0,size=0):
            struct.pack_into('<IIQQQQIIQQ',data,64+i*64,names.index(name),kind,
                             0,8192,len(data),len(body),link,0,1,size)
            data.extend(body)
        add(1,b'.data',b'DISTINCT')
        add(2,b'.symtab',struct.pack('<IBBHQQ',1,17,0,11,8198,5*N),2,3,24)
        add(3,b'.strtab',b'\0utsname\0',3)
        add(4,b'.shstrtab',names,3)
        add(11,b'.data',self.payload)
        result=probe(bytes(data))
        self.assertEqual(result['data'][0]['digest'],sha(b'DISTINCT'))
        self.assertEqual(result['data'][1]['digest'],sha(self.payload))
        self.assertEqual(result['target'],sha(predict(self.payload,6,NEW)))
        # Redirecting the symbol at a section with the same name is unsafe.
        struct.pack_into('<H',data,64+12*64+len(b'DISTINCT')+6,1)
        with self.assertRaises(ValueError):
            probe(bytes(data))

    def test_bad_arguments(self):
        for offset,name in ((-1,NEW),(6,NEW+b'0'),(0,NEW),(7,NEW)):
            with self.assertRaises(ValueError):
                predict(self.payload,offset,name)


if __name__=='__main__':
    unittest.main()
